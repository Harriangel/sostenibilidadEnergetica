"""Turbina Pelton: triángulos de velocidad, rendimiento hidráulico y dimensionamiento del rodete.

Implementa las hojas «Pelton» y «Pelton_V2» (secciones 1 y 2 de
docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md), con salida absoluta α2 = 90° y sin
fricción en la cuchara (w2 = w1).
"""
import math

from energias.hidraulica.seleccionTurbina import VelocidadEspecifica, VelocidadSincronica


class TurbinaPelton:
    """Pelton de uno o varios inyectores.

    El rodete se fija con su diámetro (hoja «Pelton») o con la relación de velocidades u/v1
    (hoja «Pelton_V2»); se da uno de los dos.
    """

    relacionMaxima = 0.5            # u/v1 ≤ 0,5 para que exista β2 (arccos ≤ 1)
    relacionOptima = (0.45, 0.47)   # rango usual de u/v1
    relacionDiametrosMinima = 7.0   # Dm/d usual mayor que unos 7–8
    proporcionesCuchara = {"ancho": 2.5, "longitud": 2.1, "profundidad": 0.85}  # B, L y T en múltiplos de d

    def __init__(
        self,
        alturaNeta: float,
        velocidadGiro: float,
        coeficienteInyector: float = 0.97,
        diametroRodete: float = None,
        relacionVelocidades: float = None,
        caudal: float = None,
        numeroChorros: int = 1,
        eficienciaGlobal: float = None,
        densidadAgua: float = 1000.0,
        gravedad: float = 9.81,
        frecuenciaRed: float = None,
    ):
        """
        alturaNeta: Hn (m). velocidadGiro: n (rpm). coeficienteInyector: kv.
        diametroRodete: Dm (m) o relacionVelocidades: u/v1 (uno de los dos).
        caudal: Q total (m³/s), opcional; con él se dimensionan el chorro y las cucharas y se calcula la potencia.
        numeroChorros: inyectores; el caudal se reparte por igual entre ellos.
        eficienciaGlobal: η para la potencia; si es None se usa el rendimiento hidráulico calculado.
        frecuenciaRed: Hz; si se da, se compara n con la velocidad sincrónica más cercana.
        """
        for nombre, valor in (("altura neta", alturaNeta), ("velocidad de giro", velocidadGiro), ("densidad del agua", densidadAgua), ("gravedad", gravedad)):
            if valor <= 0:
                raise ValueError(f"El valor de {nombre} debe ser positivo (se recibió {valor}).")
        if not 0 < coeficienteInyector <= 1:
            raise ValueError(f"El coeficiente del inyector kv debe estar en (0, 1] (se recibió {coeficienteInyector}).")
        if (diametroRodete is None) == (relacionVelocidades is None):
            raise ValueError("Indica el diámetro del rodete o la relación de velocidades u/v1 (uno de los dos).")
        if diametroRodete is not None and diametroRodete <= 0:
            raise ValueError("El diámetro del rodete debe ser positivo.")
        if relacionVelocidades is not None and not 0 < relacionVelocidades <= self.relacionMaxima:
            raise ValueError(f"La relación u/v1 debe estar en (0; 0,5] (se recibió {relacionVelocidades}).")
        if caudal is not None and caudal <= 0:
            raise ValueError("El caudal debe ser positivo.")
        if int(numeroChorros) != numeroChorros or numeroChorros < 1:
            raise ValueError("El número de chorros debe ser un entero mayor o igual que 1.")
        if eficienciaGlobal is not None and not 0 < eficienciaGlobal <= 1:
            raise ValueError("La eficiencia global debe estar en (0, 1].")
        self.alturaNeta = alturaNeta
        self.velocidadGiro = velocidadGiro
        self.coeficienteInyector = coeficienteInyector
        self.diametroRodete = diametroRodete
        self.relacionVelocidades = relacionVelocidades
        self.caudal = caudal
        self.numeroChorros = int(numeroChorros)
        self.eficienciaGlobal = eficienciaGlobal
        self.densidadAgua = densidadAgua
        self.gravedad = gravedad
        self.frecuenciaRed = frecuenciaRed

    def calcularTriangulos(self) -> dict:
        """Velocidades, pérdidas, altura de Euler y rendimiento hidráulico."""
        g, H = self.gravedad, self.alturaNeta
        velocidadTeorica = math.sqrt(2 * g * H)
        velocidadChorro = self.coeficienteInyector * velocidadTeorica
        perdidaInyector = (velocidadTeorica**2 - velocidadChorro**2) / (2 * g)
        velocidadAngular = self.velocidadGiro * 2 * math.pi / 60
        if self.diametroRodete is not None:
            diametro = self.diametroRodete
            velocidadArrastre = velocidadAngular * diametro / 2
        else:
            velocidadArrastre = self.relacionVelocidades * velocidadChorro
            diametro = 2 * velocidadArrastre / velocidadAngular
        relacion = velocidadArrastre / velocidadChorro
        if relacion > self.relacionMaxima:
            raise ValueError(
                f"u/v1 = {relacion:.3f} supera 0,5: con α2 = 90° no existe el ángulo β2 (arccos > 1). "
                "Reduce el diámetro del rodete o la velocidad de giro."
            )
        relativaEntrada = velocidadChorro - velocidadArrastre
        relativaSalida = relativaEntrada
        anguloSalida = math.degrees(math.acos(velocidadArrastre / relativaSalida))
        velocidadSalida = relativaSalida * math.sin(math.radians(anguloSalida))
        perdidaSalida = velocidadSalida**2 / (2 * g)
        alturaEuler = velocidadArrastre * (velocidadChorro - velocidadArrastre) * (1 + math.cos(math.radians(anguloSalida))) / g
        return {
            "velocidadTeorica": velocidadTeorica,
            "velocidadChorro": velocidadChorro,
            "perdidaInyector": perdidaInyector,
            "velocidadAngular": velocidadAngular,
            "diametroRodete": diametro,
            "velocidadArrastre": velocidadArrastre,
            "relacionVelocidades": relacion,
            "velocidadRelativaEntrada": relativaEntrada,
            "velocidadRelativaSalida": relativaSalida,
            "anguloSalidaRelativo": anguloSalida,
            "velocidadSalida": velocidadSalida,
            "perdidaSalida": perdidaSalida,
            "alturaEuler": alturaEuler,
            "alturaEulerComprobacion": H - (perdidaInyector + perdidaSalida),
            "alturaEulerSimplificada": velocidadArrastre * velocidadChorro / g,
            "rendimientoHidraulico": alturaEuler / H,
        }

    def dimensionarChorroYCucharas(self, velocidadChorro: float, diametroRodete: float) -> dict:
        """Diámetro de cada chorro, cucharas y número de cucharas (requiere el caudal)."""
        caudalPorChorro = self.caudal / self.numeroChorros
        diametroChorro = math.sqrt(4 * caudalPorChorro / (math.pi * velocidadChorro))
        cucharasExcel = math.pi * diametroRodete / (2 * diametroChorro)
        return {
            "caudalPorChorro": caudalPorChorro,
            "diametroChorro": diametroChorro,
            "relacionDiametros": diametroRodete / diametroChorro,
            "anchoCuchara": self.proporcionesCuchara["ancho"] * diametroChorro,
            "longitudCuchara": self.proporcionesCuchara["longitud"] * diametroChorro,
            "profundidadCuchara": self.proporcionesCuchara["profundidad"] * diametroChorro,
            "numeroCucharas": int(math.floor(cucharasExcel + 0.5)),
            "numeroCucharasEmpirico": int(math.floor(diametroRodete / (2 * diametroChorro) + 15 + 0.5)),
        }

    def calcular(self) -> dict:
        """Triángulos y, si hay caudal, chorro, cucharas, potencia y velocidad específica; con advertencias."""
        resultados = self.calcularTriangulos()
        advertencias = []
        relacion = resultados["relacionVelocidades"]
        if not self.relacionOptima[0] <= relacion <= self.relacionOptima[1]:
            advertencias.append(f"u/v1 = {relacion:.3f} fuera del rango usual de la Pelton (0,45 a 0,47).")
        if self.caudal is not None:
            resultados.update(self.dimensionarChorroYCucharas(resultados["velocidadChorro"], resultados["diametroRodete"]))
            eficiencia = self.eficienciaGlobal if self.eficienciaGlobal is not None else resultados["rendimientoHidraulico"]
            potencia = eficiencia * self.densidadAgua * self.gravedad * self.caudal * self.alturaNeta
            resultados.update({
                "eficienciaPotencia": eficiencia,
                "potencia_W": potencia,
                "potencia_CV": potencia / VelocidadEspecifica.vatiosPorCV,
                "velocidadEspecifica": VelocidadEspecifica.calcular(self.velocidadGiro, potencia / 1000, self.alturaNeta),
                "velocidadEspecificaPorChorro": VelocidadEspecifica.calcular(
                    self.velocidadGiro, potencia / 1000 / self.numeroChorros, self.alturaNeta
                ),
            })
            if resultados["relacionDiametros"] < self.relacionDiametrosMinima:
                advertencias.append(
                    f"Dm/d = {resultados['relacionDiametros']:.1f} es bajo (lo usual es más de 7 a 8): considera más inyectores."
                )
            if self.eficienciaGlobal is not None and self.eficienciaGlobal > resultados["rendimientoHidraulico"]:
                advertencias.append(
                    f"La eficiencia global ({self.eficienciaGlobal:.3f}) supera el rendimiento hidráulico calculado "
                    f"({resultados['rendimientoHidraulico']:.3f}); revisa el esquema de eficiencias."
                )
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
