r"""Ejecución por consola de las corrientes marinas: recurso en un punto y energía de una turbina de corriente.

Uso, desde la raíz del repositorio y con el paquete instalado (python -m pip install -e .[mar]):
    python scripts\ejecutarCorrientes.py

Edita los parámetros de abajo. Por defecto analiza el piloto de Cozumel con el NetCDF de GLORYS12V1
(1993–2025); guarda tablas y gráficas en outputs/mar/.
"""
from pathlib import Path

import polars as pl

from energias.comun.graficadorRecursoCinetico import GraficadorRecursoCinetico
from energias.comun.recursoCinetico import TurbinaCinetica
from energias.mar.corrientes import AnalisisCorrientes, LectorCopernicus

raiz = Path(__file__).resolve().parent.parent

# Parámetros editables
parametrosDatos = {
    "rutas": [raiz / "data" / "mar" / "cozumelGlorys12v1Diario1993a2025.nc"],  # archivos del mismo producto
    "latitud": 20.5553,          # grados decimales
    "longitud": -86.9290,        # negativa al oeste
    "profundidadEje": 13.5,      # m bajo la superficie
}
parametrosTurbina = {            # piloto de Cozumel (Alcérreca-Huerta et al., 2019)
    "diametro": 3.0,             # m
    "velocidadArranque": 0.69,   # m/s
    "velocidadNominal": 1.5,     # m/s
    "velocidadCorte": None,      # m/s; None sin corte
    "coeficientePotencia": 0.35,
    "disponibilidad": 0.85,
}
parametrosAnalisis = {"densidad": AnalisisCorrientes.densidadPorDefecto, "filtroIqr": False}


class EjecucionCorrientes:
    """Lee el NetCDF, calcula, imprime y guarda el análisis de corrientes."""

    carpetaSalidas = raiz / "outputs" / "mar"

    def __init__(self, parametrosDatos: dict, parametrosTurbina: dict, parametrosAnalisis: dict):
        self.metadatos, serie = LectorCopernicus(parametrosDatos["rutas"]).leer(
            parametrosDatos["latitud"], parametrosDatos["longitud"], parametrosDatos["profundidadEje"]
        )
        self.turbina = TurbinaCinetica(**parametrosTurbina)
        self.analisis = AnalisisCorrientes(serie, self.turbina, **parametrosAnalisis)
        self.graficador = GraficadorRecursoCinetico(self.carpetaSalidas)

    def imprimir(self, r: dict) -> None:
        m, e, w, en = self.metadatos, r["estadisticos"], r["weibull"], r["energia"]
        serie = r["serie"]
        print(f"Producto: {m['descripcionProducto']} ({m['producto']})")
        print(f"Celda ({m['celda'][0]:.4f}; {m['celda'][1]:.4f}) a {m['distanciaCelda_grados']:.3f}° ({m['distanciaCelda_km']:.1f} km) | "
              f"nivel {m['profundidadNivel']:.3f} m | {serie.height:,} días ({serie['Fecha'].min():%Y-%m-%d} a {serie['Fecha'].max():%Y-%m-%d})")
        print(f"\nv̄ = {e['velocidadMedia']:.5f} m/s | σ = {e['desviacionEstandar']:.5f} | P_teo/A = {e['densidadPotenciaTeorica']:.2f} | "
              f"P_real/A = {e['densidadPotenciaReal']:.2f} W/m² | Fe = {e['factorEnergia']:.5f} | v_cub = {e['velocidadCubica']:.5f} m/s")
        print(f"Weibull: k = {w['forma']:.4f}, c = {w['escala']:.5f} m/s (c_mle = {w['escalaMaximaVerosimilitud']:.5f}) | "
              f"P_W/A = {e['densidadPotenciaWeibull']:.2f} | P_R/A = {e['densidadPotenciaRayleigh']:.2f} W/m²")
        print(f"Dirección media hacia la que fluye: {r['direccionMediaHacia']:.2f}° | sector predominante {r['direccionPredominante']['direccion']:g}° "
              f"({r['direccionPredominante']['porcentaje']:.1f} %)")
        print(f"\nTurbina: P_nom = {en['potenciaNominal_W'] / 1000:.4f} kW | E = {en['energia_Wh'] / 1e6:.4f} MWh/año | FP = {en['factorPlanta']:.4f} | "
              f"E_serie = {r['energiaSerie_Wh'] / 1e6:.4f} MWh/año ({r['diferenciaValidacion']:+.2%})")
        print("\nClimatología mensual:")
        with pl.Config(tbl_rows=12, float_precision=4, tbl_hide_dataframe_shape=True):
            print(r["climatologia"])
        for advertencia in m["advertencias"] + r["advertencias"]:
            print(f"Advertencia: {advertencia}")
        for limitacion in r["limitaciones"]:
            print(f"Limitación: {limitacion}")

    def guardar(self, r: dict) -> Path:
        self.carpetaSalidas.mkdir(parents=True, exist_ok=True)
        r["serie"].write_csv(self.carpetaSalidas / "serieCorriente.csv")
        r["climatologia"].write_csv(self.carpetaSalidas / "climatologiaMensual.csv")
        r["rosa"].write_csv(self.carpetaSalidas / "rosaCorrientes.csv")
        d = r["discretizacion"]
        pl.DataFrame({"Velocidad_ms": d["velocidades"], "Probabilidad": d["probabilidades"],
                      "Aporte_W": r["energia"]["aportes_W"]}).write_csv(self.carpetaSalidas / "discretizacionCorriente.csv")
        for nombre, figura in self.graficador.figurasResultados(r, self.turbina, "agua").items():
            self.graficador.guardarFigura(figura, f"{nombre}Corriente")
        return self.carpetaSalidas

    def ejecutar(self) -> dict:
        resultados = self.analisis.calcular()
        self.imprimir(resultados)
        print(f"\nResultados exportados en: {self.guardar(resultados)}")
        return resultados


if __name__ == "__main__":
    EjecucionCorrientes(parametrosDatos, parametrosTurbina, parametrosAnalisis).ejecutar()
