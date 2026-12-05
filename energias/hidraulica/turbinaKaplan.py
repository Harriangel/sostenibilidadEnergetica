"""Turbina Kaplan: velocidad específica, caudal y diámetros (hoja «Kaplan», sección 4 de
docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md).

Por decisión de la especificación, los coeficientes de diseño (z, Ca², η*) vienen del gráfico de
Agüera Soriano (2001) digitalizado; también pueden darse como entrada para reproducir el Excel.
"""
import math

from energias.hidraulica.curvasAguera import CurvasDisenoAguera
from energias.hidraulica.seleccionTurbina import SeleccionTurbina, VelocidadEspecifica, VelocidadSincronica


class TurbinaKaplan:
    """Kaplan dimensionada a partir de la altura neta, la potencia y la velocidad de giro."""

    def __init__(
        self,
        alturaNeta: float,
        potenciaKW: float,
        velocidadGiro: float,
        relacionDiametros: float = 0.4,
        rendimiento: float = None,
        coeficienteDescarga2: float = None,
        numeroAlabes: int = None,
        densidadAgua: float = 1000.0,
        gravedad: float = 9.81,
        frecuenciaRed: float = None,
    ):
        """
        relacionDiametros: Di/De (el gráfico da 0,4 a 0,5).
        rendimiento, coeficienteDescarga2, numeroAlabes: None los toma del gráfico de Agüera Soriano en ns.
        El rendimiento es el global usado para el caudal: Q = Pe / (η·ρ·g·H).
        """
        for nombre, valor in (("altura neta", alturaNeta), ("potencia", potenciaKW), ("velocidad de giro", velocidadGiro),
                              ("densidad del agua", densidadAgua), ("gravedad", gravedad)):
            if valor <= 0:
                raise ValueError(f"El valor de {nombre} debe ser positivo (se recibió {valor}).")
        if not 0 < relacionDiametros < 1:
            raise ValueError(f"La relación Di/De debe estar en (0, 1) (se recibió {relacionDiametros}).")
        if rendimiento is not None and not 0 < rendimiento <= 1:
            raise ValueError("El rendimiento debe estar en (0, 1].")
        if coeficienteDescarga2 is not None and coeficienteDescarga2 <= 0:
            raise ValueError("El coeficiente Ca² debe ser positivo.")
        if numeroAlabes is not None and (int(numeroAlabes) != numeroAlabes or numeroAlabes < 2):
            raise ValueError("El número de álabes debe ser un entero mayor o igual que 2.")
        self.alturaNeta = alturaNeta
        self.potenciaKW = potenciaKW
        self.velocidadGiro = velocidadGiro
        self.relacionDiametros = relacionDiametros
        self.rendimiento = rendimiento
        self.coeficienteDescarga2 = coeficienteDescarga2
        self.numeroAlabes = numeroAlabes
        self.densidadAgua = densidadAgua
        self.gravedad = gravedad
        self.frecuenciaRed = frecuenciaRed

    def calcular(self) -> dict:
        g, H = self.gravedad, self.alturaNeta
        ns = VelocidadEspecifica.calcular(self.velocidadGiro, self.potenciaKW, H)
        grafico = CurvasDisenoAguera.relacionesKaplan(ns)
        advertencias = list(grafico["advertencias"])
        rendimiento = self.rendimiento if self.rendimiento is not None else grafico["rendimiento"]
        coeficiente2 = self.coeficienteDescarga2 if self.coeficienteDescarga2 is not None else grafico["coeficienteDescarga2"]
        numeroAlabes = int(self.numeroAlabes) if self.numeroAlabes is not None else grafico["numeroAlabes"]

        coeficienteDescarga = math.sqrt(coeficiente2)
        velocidadAxial = coeficienteDescarga * math.sqrt(2 * g * H)
        caudal = self.potenciaKW * 1000 / (rendimiento * self.densidadAgua * g * H)
        diametroExterior = math.sqrt(4 * caudal / (math.pi * velocidadAxial * (1 - self.relacionDiametros**2)))
        diametroInterior = self.relacionDiametros * diametroExterior

        seleccion = SeleccionTurbina.candidatas(ns, H)
        if not seleccion.filter(seleccion["Familia"] == "Kaplan").height:
            advertencias.append(f"ns = {ns:.1f} no corresponde a una Kaplan según la tabla de selección.")
        referencia = SeleccionTurbina.referenciaKaplanPorSalto(H)
        resultados = {
            "velocidadEspecifica": ns,
            "velocidadEspecificaAdimensional": VelocidadEspecifica.adimensional(self.velocidadGiro, self.potenciaKW, H, self.densidadAgua, g),
            "potencia_CV": VelocidadEspecifica.potenciaEnCV(self.potenciaKW),
            "rendimiento": rendimiento,
            "coeficienteDescarga2": coeficiente2,
            "coeficienteDescarga": coeficienteDescarga,
            "numeroAlabes": numeroAlabes,
            "relacionAnchoDiametro": grafico["relacionAnchoDiametro"],
            "velocidadAxial": velocidadAxial,
            "caudal": caudal,
            "diametroExterior": diametroExterior,
            "diametroInterior": diametroInterior,
            "relacionDiametros": self.relacionDiametros,
            "grafico": grafico,
            "referenciaPorSalto": referencia,
            "fuenteCoeficientes": {
                "rendimiento": "entrada" if self.rendimiento is not None else "Agüera Soriano (2001)",
                "coeficienteDescarga2": "entrada" if self.coeficienteDescarga2 is not None else "Agüera Soriano (2001)",
                "numeroAlabes": "entrada" if self.numeroAlabes is not None else "Agüera Soriano (2001)",
            },
        }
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
