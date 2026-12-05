r"""Ejecución por consola del diseño de turbinas hidráulicas (casos del libro Diseño_de_una_turbina.xlsx).

Uso, desde la raíz del repositorio y con el paquete instalado (python -m pip install -e .):
    python scripts\ejecutarTurbinas.py

Calcula la tubería y la altura neta, la velocidad específica, las turbinas candidatas y el diseño de
la Pelton (hojas Pelton y Pelton_V2), la Francis (problema inverso) y la Kaplan (central de Aschach).
Edita los parámetros de abajo. Guarda las gráficas en outputs/hidraulica/turbinas/.
"""
from pathlib import Path

import polars as pl

from energias.hidraulica.curvasAguera import CurvasDisenoAguera
from energias.hidraulica.disenoTuberiaForzada import DisenoTuberiaForzada
from energias.hidraulica.graficadorTurbinas import GraficadorTurbinas
from energias.hidraulica.seleccionTurbina import SeleccionTurbina, VelocidadEspecifica
from energias.hidraulica.turbinaFrancis import TurbinaFrancis
from energias.hidraulica.turbinaKaplan import TurbinaKaplan
from energias.hidraulica.turbinaPelton import TurbinaPelton

# Parámetros editables (valores de la hoja Pelton_V2)
tuberia = {"diametro": 1.1, "velocidad": 5.0, "longitud": 630.0, "saltoBruto": 400.0, "rugosidadMm": 0.2, "gravedad": 9.8}
pelton = {"velocidadGiro": 500, "coeficienteInyector": 0.98, "relacionVelocidades": 0.46, "caudal": 4.7517,
          "numeroChorros": 2, "eficienciaGlobal": 0.92, "gravedad": 9.8, "frecuenciaRed": 60}
francis = {"diametroEntrada": 0.38, "diametroSalida": 0.26, "anchoEntrada": 0.06, "anchoSalida": 0.18,
           "potenciaKW": 186, "velocidadGiro": 950, "rendimientoHidraulico": 0.9, "rendimientoMecanico": 0.98}
kaplan = {"alturaNeta": 17.5, "potenciaKW": 100_000 * VelocidadEspecifica.vatiosPorCV / 1000, "velocidadGiro": 68.2,
          "relacionDiametros": 0.4, "frecuenciaRed": 50}


class EjecucionTurbinas:
    """Calcula, imprime y guarda el diseño de las turbinas."""

    carpetaSalidas = Path(__file__).resolve().parent.parent / "outputs" / "hidraulica" / "turbinas"

    def __init__(self):
        self.graficador = GraficadorTurbinas(self.carpetaSalidas)

    @staticmethod
    def imprimir(titulo: str, filas: list) -> None:
        print(f"\n{titulo}")
        print("-" * len(titulo))
        for etiqueta, valor, unidad in filas:
            print(f"  {etiqueta:<42}{valor:>16}  {unidad}")

    @staticmethod
    def imprimirAdvertencias(advertencias: list) -> None:
        for advertencia in advertencias:
            print(f"  Advertencia: {advertencia}")

    def ejecutarPelton(self) -> dict:
        datos = dict(tuberia)
        tubo = DisenoTuberiaForzada(rugosidadMm=datos.pop("rugosidadMm"), gravedad=datos.pop("gravedad"))
        caudal = DisenoTuberiaForzada.caudalDesdeVelocidad(datos.pop("velocidad"), datos["diametro"])
        perdidas = tubo.calcularAlturaNeta(caudal, **datos)
        self.imprimir("Tubería forzada (hoja Pelton_V2)", [
            ("Caudal", f"{caudal:.5f}", "m³/s"),
            ("Número de Reynolds", f"{perdidas['reynolds']:,.0f}", ""),
            ("Factor de fricción f (Colebrook)", f"{perdidas['factorFriccion']:.8f}", ""),
            ("Pérdida por fricción hf", f"{perdidas['perdidaFriccion']:.5f}", "m"),
            ("Altura neta Hn", f"{perdidas['alturaNeta']:.4f}", "m"),
        ])
        resultado = TurbinaPelton(alturaNeta=perdidas["alturaNeta"], **pelton).calcular()
        candidatas = SeleccionTurbina.candidatas(resultado["velocidadEspecifica"], perdidas["alturaNeta"])
        print(f"\nTurbinas candidatas para ns = {resultado['velocidadEspecifica']:.1f} y H = {perdidas['alturaNeta']:.1f} m:")
        for fila in candidatas.iter_rows(named=True):
            print(f"  - {fila['Tipo']}{'' if fila['DentroRangoSalto'] else ' (' + fila['Advertencia'] + ')'}")
        self.imprimir(f"Pelton con {pelton['numeroChorros']} inyectores", [
            ("Potencia", f"{resultado['potencia_W'] / 1e6:.4f}", "MW"),
            ("ns total / por chorro", f"{resultado['velocidadEspecifica']:.1f} / {resultado['velocidadEspecificaPorChorro']:.1f}", ""),
            ("Velocidad del chorro v1", f"{resultado['velocidadChorro']:.4f}", "m/s"),
            ("Velocidad de arrastre u", f"{resultado['velocidadArrastre']:.4f}", "m/s"),
            ("Ángulo de salida relativo β2", f"{resultado['anguloSalidaRelativo']:.4f}", "°"),
            ("Altura de Euler Ht", f"{resultado['alturaEuler']:.4f}", "m"),
            ("Rendimiento hidráulico ηh", f"{resultado['rendimientoHidraulico']:.6f}", ""),
            ("Diámetro del rodete Dm", f"{resultado['diametroRodete']:.4f}", "m"),
            ("Diámetro de cada chorro d", f"{resultado['diametroChorro']:.4f}", "m"),
            ("Dm/d", f"{resultado['relacionDiametros']:.2f}", ""),
            ("Cuchara: ancho, longitud, profundidad", f"{resultado['anchoCuchara']:.3f}, {resultado['longitudCuchara']:.3f}, {resultado['profundidadCuchara']:.3f}", "m"),
            ("Cucharas (fórmula del Excel / empírica)", f"{resultado['numeroCucharas']} / {resultado['numeroCucharasEmpirico']}", ""),
        ])
        self.imprimirAdvertencias(resultado["advertencias"])
        self.graficador.guardarFigura(self.graficador.crearFiguraSeleccion(resultado["velocidadEspecifica"], perdidas["alturaNeta"]), "seleccionPelton")
        self.graficador.guardarFigura(self.graficador.crearFiguraTriangulosPelton(resultado), "triangulosPelton")
        return resultado

    def ejecutarFrancis(self) -> dict:
        resultado = TurbinaFrancis(**francis).calcular()
        self.imprimir("Francis (problema inverso de la hoja Francis)", [
            ("Altura neta H", f"{resultado['alturaNeta']:.4f}", "m"),
            ("Caudal Q", f"{resultado['caudal']:.6f}", "m³/s"),
            ("u1 / u2", f"{resultado['velocidadArrastreEntrada']:.4f} / {resultado['velocidadArrastreSalida']:.4f}", "m/s"),
            ("v1 / w1", f"{resultado['velocidadAbsolutaEntrada']:.3f} / {resultado['velocidadRelativaEntrada']:.3f}", "m/s"),
            ("v2 / w2", f"{resultado['velocidadAbsolutaSalida']:.3f} / {resultado['velocidadRelativaSalida']:.3f}", "m/s"),
            ("Ángulo α1", f"{resultado['anguloEntradaAbsoluto']:.4f}", "°"),
            ("Ángulo β2", f"{resultado['anguloSalidaRelativo']:.4f}", "°"),
            ("Pérdida a la salida v2²/2g", f"{resultado['perdidaSalida']:.3f}", "m"),
            ("Velocidad específica ns", f"{resultado['velocidadEspecifica']:.1f}", ""),
        ])
        print("\nRelaciones de la Francis en el gráfico de Agüera Soriano (informativo):")
        with pl.Config(tbl_hide_dataframe_shape=True, float_precision=4, tbl_width_chars=120):
            print(CurvasDisenoAguera.relacionesFrancis(resultado["velocidadEspecifica"]).select("Descripcion", "Valor", "Unidad", "DentroRango"))
        self.graficador.guardarFigura(self.graficador.crearFiguraTriangulosFrancis(resultado), "triangulosFrancis")
        return resultado

    def ejecutarKaplan(self) -> dict:
        resultado = TurbinaKaplan(**kaplan).calcular()
        excel = TurbinaKaplan(**kaplan, rendimiento=0.94, coeficienteDescarga2=0.26, numeroAlabes=6).calcular()
        self.imprimir("Kaplan (central de Aschach): gráfico de Agüera Soriano | coeficientes del Excel", [
            ("Velocidad específica ns", f"{resultado['velocidadEspecifica']:.3f}", ""),
            ("Ωs adimensional", f"{resultado['velocidadEspecificaAdimensional']:.3f}", ""),
            ("Número de álabes z", f"{resultado['numeroAlabes']} | {excel['numeroAlabes']}", ""),
            ("Ca²", f"{resultado['coeficienteDescarga2']:.5f} | {excel['coeficienteDescarga2']:.5f}", ""),
            ("Rendimiento η", f"{resultado['rendimiento']:.4f} | {excel['rendimiento']:.4f}", ""),
            ("Velocidad axial va", f"{resultado['velocidadAxial']:.3f} | {excel['velocidadAxial']:.3f}", "m/s"),
            ("Caudal Q", f"{resultado['caudal']:.2f} | {excel['caudal']:.2f}", "m³/s"),
            ("Diámetro exterior De", f"{resultado['diametroExterior']:.3f} | {excel['diametroExterior']:.3f}", "m"),
            ("Diámetro interior Di", f"{resultado['diametroInterior']:.3f} | {excel['diametroInterior']:.3f}", "m"),
            ("Referencia por salto: z y Di/De", f"{resultado['referenciaPorSalto']['numeroAlabes']:.1f} y {resultado['referenciaPorSalto']['relacionDiametros']:.3f}", ""),
        ])
        self.imprimirAdvertencias(resultado["advertencias"])
        self.graficador.guardarFigura(self.graficador.crearFiguraCurvasAguera(resultado["velocidadEspecifica"], "Kaplan"), "curvasAgueraKaplan")
        return resultado

    def ejecutar(self) -> None:
        self.ejecutarPelton()
        self.ejecutarFrancis()
        self.ejecutarKaplan()
        print(f"\nGráficas exportadas en: {self.carpetaSalidas}")


if __name__ == "__main__":
    EjecucionTurbinas().ejecutar()
