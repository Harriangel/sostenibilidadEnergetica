"""Turbina Francis: problema inverso de la hoja «Francis» (sección 3 de
docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md).

A partir de la geometría del rodete, la velocidad de giro y la potencia, calcula la altura, el caudal,
los triángulos de velocidad y los ángulos, con entrada relativa radial (β1 = 90°) y salida absoluta sin
giro (α2 = 90°). Los ángulos se devuelven en grados (la hoja los daba en radianes rotulados como grados).
"""
import math

from energias.hidraulica.seleccionTurbina import VelocidadEspecifica, VelocidadSincronica


class TurbinaFrancis:
    """Francis con β1 = 90° y α2 = 90°; rendimiento volumétrico 1 y sin espesor de álabes."""

    def __init__(
        self,
        diametroEntrada: float,
        diametroSalida: float,
        anchoEntrada: float,
        anchoSalida: float,
        potenciaKW: float,
        velocidadGiro: float,
        rendimientoHidraulico: float = 0.9,
        rendimientoMecanico: float = 0.98,
        densidadAgua: float = 1000.0,
        gravedad: float = 9.81,
        frecuenciaRed: float = None,
    ):
        for nombre, valor in (
            ("diámetro de entrada", diametroEntrada), ("diámetro de salida", diametroSalida),
            ("ancho de entrada", anchoEntrada), ("ancho de salida", anchoSalida), ("potencia", potenciaKW),
            ("velocidad de giro", velocidadGiro), ("densidad del agua", densidadAgua), ("gravedad", gravedad),
        ):
            if valor <= 0:
                raise ValueError(f"El valor de {nombre} debe ser positivo (se recibió {valor}).")
        for nombre, valor in (("rendimiento hidráulico", rendimientoHidraulico), ("rendimiento mecánico", rendimientoMecanico)):
            if not 0 < valor <= 1:
                raise ValueError(f"El {nombre} debe estar en (0, 1] (se recibió {valor}).")
        self.diametroEntrada = diametroEntrada
        self.diametroSalida = diametroSalida
        self.anchoEntrada = anchoEntrada
        self.anchoSalida = anchoSalida
        self.potenciaKW = potenciaKW
        self.velocidadGiro = velocidadGiro
        self.rendimientoHidraulico = rendimientoHidraulico
        self.rendimientoMecanico = rendimientoMecanico
        self.densidadAgua = densidadAgua
        self.gravedad = gravedad
        self.frecuenciaRed = frecuenciaRed

    def calcular(self) -> dict:
        g = self.gravedad
        velocidadAngular = self.velocidadGiro * 2 * math.pi / 60
        arrastreEntrada = velocidadAngular * self.diametroEntrada / 2
        arrastreSalida = arrastreEntrada * self.diametroSalida / self.diametroEntrada
        alturaEuler = arrastreEntrada**2 / g  # β1 = 90°: vu1 = u1; α2 = 90°: vu2 = 0
        alturaNeta = alturaEuler / self.rendimientoHidraulico
        caudal = self.potenciaKW * 1000 / (
            self.rendimientoHidraulico * self.rendimientoMecanico * self.densidadAgua * g * alturaNeta
        )
        meridianaEntrada = caudal / (math.pi * self.diametroEntrada * self.anchoEntrada)
        meridianaSalida = caudal / (math.pi * self.diametroSalida * self.anchoSalida)
        anguloEntradaAbsoluto = math.atan(meridianaEntrada / arrastreEntrada)
        anguloSalidaRelativo = math.atan(meridianaSalida / arrastreSalida)
        velocidadSalida = meridianaSalida
        resultados = {
            "velocidadAngular": velocidadAngular,
            "velocidadArrastreEntrada": arrastreEntrada,
            "velocidadArrastreSalida": arrastreSalida,
            "alturaEuler": alturaEuler,
            "alturaNeta": alturaNeta,
            "caudal": caudal,
            "velocidadMeridianaEntrada": meridianaEntrada,
            "velocidadMeridianaSalida": meridianaSalida,
            "anguloEntradaAbsoluto": math.degrees(anguloEntradaAbsoluto),
            "anguloEntradaAbsoluto_rad": anguloEntradaAbsoluto,
            "anguloSalidaRelativo": math.degrees(anguloSalidaRelativo),
            "anguloSalidaRelativo_rad": anguloSalidaRelativo,
            "velocidadAbsolutaEntrada": math.hypot(arrastreEntrada, meridianaEntrada),
            "velocidadRelativaEntrada": meridianaEntrada,
            "velocidadRelativaSalida": math.hypot(arrastreSalida, meridianaSalida),
            "velocidadAbsolutaSalida": velocidadSalida,
            "perdidaSalida": velocidadSalida**2 / (2 * g),
            "velocidadEspecifica": VelocidadEspecifica.calcular(self.velocidadGiro, self.potenciaKW, alturaNeta),
        }
        advertencias = []
        if self.frecuenciaRed is not None:
            sincronica = VelocidadSincronica.cercana(self.velocidadGiro, self.frecuenciaRed)
            resultados["velocidadSincronica"] = sincronica
            if not sincronica["esSincronica"]:
                advertencias.append(
                    f"n = {self.velocidadGiro:g} rpm no es sincrónica a {self.frecuenciaRed:g} Hz; la más cercana es "
                    f"{sincronica['velocidadSincronica']:.2f} rpm ({sincronica['paresPolos']} pares de polos)."
                )
        resultados["advertencias"] = advertencias
        return resultados
