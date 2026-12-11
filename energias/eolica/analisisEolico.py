"""Análisis del recurso eólico: preprocesamiento, estadísticos, Weibull, energía anual y parque con estela.

Orquesta las secciones 3.1 a 7 de docs/especificaciones/vientoCorrientes/
Metodologia_caracterizacion_velocidad_viento_agua.md con las correcciones de especificacionPlataforma.md.
"""
import math

import numpy as np
import polars as pl

from energias.comun.recursoCinetico import (
    Discretizacion, DistribucionWeibull, EnergiaAnual, EstadisticaVelocidad, RosaDirecciones, TurbinaCinetica,
    mediaVectorialAngulos,
)
from energias.eolica.estela import DisposicionParque, ModeloJensen, ParqueEolico


class AnalisisEolico:
    """Recurso eólico de un sitio y energía de una turbina y de un parque."""

    constanteGas = 287.05  # J/(kg·K), aire seco
    toleranciaValidacionCruzada = 0.02
    clasesRosa = (3, 6, 9, 12)
    rugosidades = {
        "Muy liso, hielo o lodo": 0.00001, "Mar abierto en calma": 0.0002, "Superficie arenosa": 0.0005,
        "Superficie nevada": 0.003, "Césped": 0.008, "Pasto áspero": 0.01, "Barbecho": 0.03, "Cultivos": 0.05,
        "Pocos árboles": 0.10, "Muchos árboles, pocos edificios": 0.25, "Bosque": 0.5, "Suburbios": 1.5,
        "Centro urbano, edificios altos": 3.0,
    }

    def __init__(
        self,
        serie: pl.DataFrame,
        alturaMedicion: float,
        turbina: TurbinaCinetica,
        alturaBuje: float,
        rugosidad: float = 0.1,
        filtroIqr: bool = True,
        presionFija_kPa: float = 101.325,
        temperaturaFija_C: float = 15.0,
        fraccionIntervalo: float = 0.05,
    ):
        """serie: DataFrame horario de los lectores (FechaHora, Velocidad_ms y opcionales Direccion_grados,
        Presion_kPa, Temperatura_C). Si faltan P o T, la densidad es constante con los valores fijos."""
        if "Velocidad_ms" not in serie.columns or serie.height < 2:
            raise ValueError("La serie debe tener la columna Velocidad_ms y al menos dos registros.")
        if alturaMedicion <= 0 or alturaBuje <= 0:
            raise ValueError("Las alturas de medición y del buje deben ser positivas.")
        if rugosidad <= 0 or alturaBuje <= rugosidad or alturaMedicion <= rugosidad:
            raise ValueError("Las alturas deben superar la longitud de rugosidad z₀ (> 0).")
        self.serieOriginal = serie
        self.alturaMedicion = alturaMedicion
        self.turbina = turbina
        self.alturaBuje = alturaBuje
        self.rugosidad = rugosidad
        self.filtroIqr = filtroIqr
        self.presionFija_kPa = presionFija_kPa
        self.temperaturaFija_C = temperaturaFija_C
        self.fraccionIntervalo = fraccionIntervalo

    # ------------------------------------------------------------------
    def densidad(self, presion_kPa, temperatura_C):
        """ρ = P·1000 / [R·(T + 273,15)] (gases ideales)."""
        return np.asarray(presion_kPa, dtype=float) * 1000 / (self.constanteGas * (np.asarray(temperatura_C, dtype=float) + 273.15))

    def factorExtrapolacion(self) -> float:
        """ln(z_h/z₀) / ln(z_med/z₀); 1 si |z_med − z_h| ≤ 0,5 m."""
        if abs(self.alturaMedicion - self.alturaBuje) <= 0.5:
            return 1.0
        return math.log(self.alturaBuje / self.rugosidad) / math.log(self.alturaMedicion / self.rugosidad)

    def preprocesar(self) -> dict:
        serie = self.serieOriginal
        filtro = EstadisticaVelocidad.filtroIqr(serie["Velocidad_ms"].to_numpy())
        if self.filtroIqr:
            serie = serie.filter(pl.Series(filtro["conservar"]))
        tieneClima = {"Presion_kPa", "Temperatura_C"} <= set(serie.columns)
        if tieneClima:
            densidadSerie = self.densidad(serie["Presion_kPa"].to_numpy(), serie["Temperatura_C"].to_numpy())
            densidad = float(self.densidad(serie["Presion_kPa"].mean(), serie["Temperatura_C"].mean()))
        else:
            densidad = float(self.densidad(self.presionFija_kPa, self.temperaturaFija_C))
            densidadSerie = np.full(serie.height, densidad)
        factor = self.factorExtrapolacion()
        serie = serie.with_columns(
            (pl.col("Velocidad_ms") * factor).alias("VelocidadBuje_ms"),
            pl.Series("Densidad_kgm3", densidadSerie),
        )
        return {"serie": serie, "filtro": filtro, "densidad": densidad, "densidadConstante": not tieneClima, "factorExtrapolacion": factor}

    def perfilHorario(self, serie: pl.DataFrame) -> pl.DataFrame:
        """Medias por hora del día: velocidad, temperatura (si hay), densidad de potencia ½·ρ_t·v_t³ y densidad del aire."""
        agregados = [
            pl.col("VelocidadBuje_ms").mean(),
            (0.5 * pl.col("Densidad_kgm3") * pl.col("VelocidadBuje_ms") ** 3).mean().alias("DensidadPotencia_Wm2"),
            pl.col("Densidad_kgm3").mean(),
        ]
        if "Temperatura_C" in serie.columns:
            agregados.append(pl.col("Temperatura_C").mean())
        return serie.group_by(pl.col("FechaHora").dt.hour().alias("Hora")).agg(agregados).sort("Hora")

    def calcular(self, disposiciones=None) -> dict:
        """disposiciones: dict {nombre: coordenadas (m)} o None para no evaluar parque."""
        prep = self.preprocesar()
        serie, densidad = prep["serie"], prep["densidad"]
        velocidad = serie["VelocidadBuje_ms"].to_numpy()
        estadisticos = EstadisticaVelocidad.calcular(velocidad, densidad, serie["Densidad_kgm3"].to_numpy())
        ajuste = DistribucionWeibull.ajustar(velocidad, estadisticos["velocidadMedia"])
        weibull = ajuste["distribucion"]
        discretizacion = Discretizacion.calcular(weibull, estadisticos["velocidadMedia"], self.fraccionIntervalo)
        energia = EnergiaAnual.calcular(self.turbina, densidad, discretizacion)
        energiaSerie = EnergiaAnual.energiaSerie(self.turbina, densidad, velocidad)
        diferencia = energia["energia_Wh"] / energiaSerie - 1 if energiaSerie > 0 else float("nan")

        advertencias = []
        if self.turbina.usaLimiteBetz:
            advertencias.append("Cp = 16/27 (límite de Betz): la energía es un máximo teórico; los rotores reales tienen Cp de 0,35 a 0,50.")
        if abs(diferencia) > self.toleranciaValidacionCruzada:
            advertencias.append(
                f"La energía con la Weibull difiere {diferencia:+.2%} de la calculada con la serie: el ajuste no representa bien la serie."
            )
        if prep["densidadConstante"]:
            advertencias.append(
                f"La serie no trae presión ni temperatura: densidad constante con {self.presionFija_kPa:g} kPa y {self.temperaturaFija_C:g} °C."
            )
        paso_s = serie["FechaHora"].diff().dt.total_seconds().median() or 3600  # cada registro cubre un paso
        duracionDias = ((serie["FechaHora"].max() - serie["FechaHora"].min()).total_seconds() + paso_s) / 86400
        if duracionDias < 365:
            advertencias.append(f"El periodo es de {duracionDias:.1f} días: un análisis real requiere al menos un año de datos.")

        resultados = {
            "serie": serie,
            "filtro": prep["filtro"],
            "registrosLeidos": self.serieOriginal.height,
            "densidadConstante": prep["densidadConstante"],
            "factorExtrapolacion": prep["factorExtrapolacion"],
            "estadisticos": estadisticos | {"densidadPotenciaWeibull": weibull.densidadPotencia(densidad)},
            "weibull": {k: v for k, v in ajuste.items() if k != "distribucion"},
            "distribucion": weibull,
            "discretizacion": discretizacion,
            "energia": energia,
            "energiaSerie_Wh": energiaSerie,
            "diferenciaValidacion": diferencia,
            "perfilHorario": self.perfilHorario(serie),
            "advertencias": advertencias,
        }
        if "Direccion_grados" in serie.columns:
            rosa = RosaDirecciones(12, self.clasesRosa)
            dfRosa = rosa.calcular(serie["Direccion_grados"].to_numpy(), velocidad)
            resultados["rosa"] = dfRosa
            resultados["clasesRosa"] = self.clasesRosa
            resultados["direccionPredominante"] = RosaDirecciones.predominante(dfRosa)
            resultados["direccionMediaVectorial"] = mediaVectorialAngulos(serie["Direccion_grados"].to_numpy())
        if disposiciones:
            modelo = ModeloJensen(self.turbina.diametro, self.alturaBuje, self.rugosidad, self.turbina.coeficienteEmpuje)
            resultados["constanteDecaimiento"] = modelo.constanteDecaimiento
            resultados["parques"] = {}
            for nombre, coordenadas in disposiciones.items():
                parque = ParqueEolico(modelo, coordenadas).calcular(
                    lambda deficit: EnergiaAnual.calcular(self.turbina, densidad, discretizacion, deficit)["energia_Wh"]
                )
                numero = len(coordenadas)
                parque["factorPlanta"] = parque["energiaParque_Wh"] / (numero * energia["potenciaNominal_W"] * 8760)
                parque["coordenadas"] = np.asarray(coordenadas, dtype=float)
                resultados["parques"][nombre] = parque
        return resultados

    def disposicionesEstandar(self, filas: int = 2, porFila: int = 2, separacionLongitudinalD: float = 5.0,
                              separacionTransversalD: float = 3.0) -> dict:
        """Filas paralelas y tresbolillo con separaciones en múltiplos del diámetro."""
        D = self.turbina.diametro
        return {
            tipo: DisposicionParque.generar(tipo, filas, porFila, separacionLongitudinalD * D, separacionTransversalD * D)
            for tipo in DisposicionParque.tipos
        }
