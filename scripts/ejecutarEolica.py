r"""Ejecución por consola del recurso eólico: estadísticos, Weibull, energía de la turbina y parque con estela.

Uso, desde la raíz del repositorio y con el paquete instalado (python -m pip install -e .):
    python scripts\ejecutarEolica.py

Edita los parámetros de abajo. Por defecto analiza Providencia (NASA POWER 2025 a 50 m) con la turbina
GW 82/1500 a 100 m; guarda tablas y gráficas en outputs/eolica/.
"""
from pathlib import Path

import polars as pl

from energias.comun.graficadorRecursoCinetico import GraficadorRecursoCinetico
from energias.comun.recursoCinetico import TurbinaCinetica
from energias.eolica.analisisEolico import AnalisisEolico
from energias.eolica.lectorViento import LectorEstacion, LectorNasaPower

raiz = Path(__file__).resolve().parent.parent

# Parámetros editables
parametrosDatos = {
    "tipo": "nasaPower",                       # "nasaPower" o "estacion" (CSV con FechaHora, Velocidad, Direccion...)
    "ruta": raiz / "data" / "eolica" / "providenciaNasaPower2025.csv",
    "alturaMedicion": None,                    # m; None la toma del archivo de NASA POWER (WS50M → 50 m)
}
parametrosTurbina = {                          # GW 82/1500 (caso de Escuintla)
    "diametro": 82.3,                          # m
    "velocidadArranque": 3.0,                  # m/s
    "potenciaNominal": 1.5e6,                  # W
    "velocidadCorte": 22.0,                    # m/s
    "coeficientePotencia": 0.45,               # Cp ≤ 16/27 (límite de Betz)
    "coeficienteEmpuje": 0.88,                 # CT, para la estela
    "disponibilidad": 1.0,
}
parametrosSitio = {
    "alturaBuje": 100.0,                       # m
    "rugosidad": 0.1,                          # z0 (m), tabla 1 de la metodología
    "filtroIqr": True,
    "presionFija_kPa": 101.13,                 # solo si la serie no trae presión (valor del Excel de Providencia)
    "temperaturaFija_C": 28.0,                 # solo si la serie no trae temperatura
}
parametrosParque = {"filas": 2, "porFila": 2, "separacionLongitudinalD": 5.0, "separacionTransversalD": 3.0}


class EjecucionEolica:
    """Lee la serie, calcula, imprime y guarda el análisis eólico."""

    carpetaSalidas = raiz / "outputs" / "eolica"

    def __init__(self, parametrosDatos: dict, parametrosTurbina: dict, parametrosSitio: dict, parametrosParque: dict):
        if parametrosDatos["tipo"] == "nasaPower":
            self.metadatos, serie = LectorNasaPower(parametrosDatos["ruta"]).leer()
        elif parametrosDatos["tipo"] == "estacion":
            self.metadatos, serie = LectorEstacion(parametrosDatos["ruta"]).leer()
        else:
            raise ValueError("El tipo de datos debe ser 'nasaPower' o 'estacion'.")
        alturaMedicion = parametrosDatos["alturaMedicion"] or self.metadatos.get("alturaMedicion")
        if alturaMedicion is None:
            raise ValueError("Indica la altura de medición del anemómetro (alturaMedicion).")
        self.turbina = TurbinaCinetica(**parametrosTurbina)
        self.analisis = AnalisisEolico(serie, alturaMedicion, self.turbina, **parametrosSitio)
        self.parametrosParque = parametrosParque
        self.graficador = GraficadorRecursoCinetico(self.carpetaSalidas)

    def imprimir(self, r: dict) -> None:
        e, w, en = r["estadisticos"], r["weibull"], r["energia"]
        print(f"Datos: {self.metadatos.get('fuente', 'estación')} | {r['registrosLeidos']:,} registros leídos, "
              f"{r['filtro']['eliminados']} eliminados por IQR ({r['filtro']['limiteInferior']:.3f} a {r['filtro']['limiteSuperior']:.3f} m/s)")
        print(f"Extrapolación de {self.analisis.alturaMedicion:g} a {self.analisis.alturaBuje:g} m: factor {r['factorExtrapolacion']:.5f}")
        print(f"\nA la altura del buje: v̄ = {e['velocidadMedia']:.4f} m/s | σ = {e['desviacionEstandar']:.4f} | IT = {e['intensidadTurbulencia']:.4f}")
        print(f"  ρ = {e['densidad']:.5f} kg/m³ | P_teo/A = {e['densidadPotenciaTeorica']:.2f} | P_real/A = {e['densidadPotenciaReal']:.2f} W/m² "
              f"| Fe = {e['factorEnergia']:.5f} | v_cub = {e['velocidadCubica']:.4f} m/s")
        print(f"  Weibull: k = {w['forma']:.4f}, c = {w['escala']:.4f} m/s (c_mle = {w['escalaMaximaVerosimilitud']:.4f}) | KS = {w['estadisticoKs']:.4f}")
        print(f"  P_W/A = {e['densidadPotenciaWeibull']:.2f} | P_R/A = {e['densidadPotenciaRayleigh']:.2f} W/m²")
        if "direccionPredominante" in r:
            p = r["direccionPredominante"]
            print(f"  Dirección predominante: {p['direccion']:g}° ({p['porcentaje']:.1f} % del tiempo) | media vectorial {r['direccionMediaVectorial']:.1f}°")
        print(f"\nTurbina: P_nom = {en['potenciaNominal_W'] / 1e6:.4f} MW | E = {en['energia_Wh'] / 1e6:,.1f} MWh/año | "
              f"FP = {en['factorPlanta']:.4f} | E_serie = {r['energiaSerie_Wh'] / 1e6:,.1f} MWh/año ({r['diferenciaValidacion']:+.2%})")
        for nombre, parque in r.get("parques", {}).items():
            print(f"\nParque en {nombre}: E = {parque['energiaParque_Wh'] / 1e6:,.1f} MWh/año | FP = {parque['factorPlanta']:.4f} | "
                  f"pérdidas por estela {parque['perdidasEstela']:.2%}")
            with pl.Config(tbl_hide_dataframe_shape=True, float_precision=4):
                print(parque["tabla"])
        for advertencia in r["advertencias"]:
            print(f"Advertencia: {advertencia}")

    def guardar(self, r: dict) -> Path:
        self.carpetaSalidas.mkdir(parents=True, exist_ok=True)
        d = r["discretizacion"]
        pl.DataFrame({"Velocidad_ms": d["velocidades"], "Probabilidad": d["probabilidades"],
                      "Potencia_W": self.turbina.potencia(d["velocidades"], r["estadisticos"]["densidad"]),
                      "Aporte_W": r["energia"]["aportes_W"]}).write_csv(self.carpetaSalidas / "discretizacion.csv")
        r["perfilHorario"].write_csv(self.carpetaSalidas / "perfilHorario.csv")
        if "rosa" in r:
            r["rosa"].write_csv(self.carpetaSalidas / "rosaVientos.csv")
        for nombre, parque in r.get("parques", {}).items():
            parque["tabla"].write_csv(self.carpetaSalidas / f"parque_{nombre}.csv")
        for nombre, figura in self.graficador.figurasResultados(r, self.turbina, "viento").items():
            self.graficador.guardarFigura(figura, nombre)
        return self.carpetaSalidas

    def ejecutar(self) -> dict:
        resultados = self.analisis.calcular(self.analisis.disposicionesEstandar(**self.parametrosParque))
        self.imprimir(resultados)
        print(f"\nResultados exportados en: {self.guardar(resultados)}")
        return resultados


if __name__ == "__main__":
    EjecucionEolica(parametrosDatos, parametrosTurbina, parametrosSitio, parametrosParque).ejecutar()
