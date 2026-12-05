"""Velocidad específica, velocidad sincrónica y selección del tipo de turbina hidráulica.

Implementa las secciones 5.1, 5.2 y 7 (puntos 2 y 3) de
docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md. La velocidad específica es la de los
ejercicios del curso: ns = n·√Pe(CV) / H^1,25, con n en rpm y H en m.
"""
import math

import numpy as np
import polars as pl


class VelocidadEspecifica:
    """Velocidad específica dimensional (ns) y adimensional (Ωs)."""

    vatiosPorCV = 735.49875  # caballo de vapor métrico: 75 kgf·m/s

    @classmethod
    def potenciaEnCV(cls, potenciaKW: float) -> float:
        return potenciaKW * 1000 / cls.vatiosPorCV

    @classmethod
    def calcular(cls, velocidadGiro: float, potenciaKW: float, alturaNeta: float) -> float:
        """ns = n · √Pe(CV) / H^1,25, con n en rpm, Pe en kW (se convierte a CV) y H en m."""
        for nombre, valor in (("velocidad de giro", velocidadGiro), ("potencia", potenciaKW), ("altura neta", alturaNeta)):
            if valor <= 0:
                raise ValueError(f"El valor de {nombre} debe ser positivo (se recibió {valor}).")
        return velocidadGiro * math.sqrt(cls.potenciaEnCV(potenciaKW)) / alturaNeta**1.25

    @staticmethod
    def adimensional(velocidadGiro: float, potenciaKW: float, alturaNeta: float, densidad: float = 1000.0, gravedad: float = 9.81) -> float:
        """Ωs = ω · √(P/ρ) / (g·H)^(5/4), con ω en rad/s y P en W."""
        omega = velocidadGiro * 2 * math.pi / 60
        return omega * math.sqrt(potenciaKW * 1000 / densidad) / (gravedad * alturaNeta) ** 1.25


class VelocidadSincronica:
    """Velocidad de giro sincrónica de un generador: n = 60·f / p (p: pares de polos)."""

    toleranciaRelativa = 1e-3  # 0,1 %: del orden del redondeo de las rpm (68,2 frente a 68,18)

    @staticmethod
    def calcular(frecuencia: float, paresPolos: int) -> float:
        if frecuencia <= 0:
            raise ValueError(f"La frecuencia debe ser positiva (se recibió {frecuencia}).")
        if int(paresPolos) != paresPolos or paresPolos < 1:
            raise ValueError(f"Los pares de polos deben ser un entero mayor o igual que 1 (se recibió {paresPolos}).")
        return 60 * frecuencia / paresPolos

    @classmethod
    def cercana(cls, velocidadGiro: float, frecuencia: float = 60.0) -> dict:
        """Velocidad sincrónica más cercana a la dada, con sus pares de polos y la diferencia relativa."""
        if velocidadGiro <= 0:
            raise ValueError(f"La velocidad de giro debe ser positiva (se recibió {velocidadGiro}).")
        paresPolos = max(1, round(60 * frecuencia / velocidadGiro))
        candidatos = [p for p in (paresPolos - 1, paresPolos, paresPolos + 1) if p >= 1]
        mejor = min(candidatos, key=lambda p: abs(cls.calcular(frecuencia, p) - velocidadGiro))
        velocidad = cls.calcular(frecuencia, mejor)
        return {
            "frecuencia": frecuencia,
            "paresPolos": mejor,
            "polos": 2 * mejor,
            "velocidadSincronica": velocidad,
            "diferenciaRelativa": (velocidad - velocidadGiro) / velocidadGiro,
            "esSincronica": abs(velocidad - velocidadGiro) / velocidadGiro <= cls.toleranciaRelativa,
        }


class SeleccionTurbina:
    """Tipos de turbina candidatos por velocidad específica, con advertencia por salto (sección 5.1).

    Decisión de la especificación: se selecciona por ns, el criterio principal; si el salto queda
    fuera del rango del tipo, se advierte sin descartar la turbina. Los rangos se solapan, así que
    se devuelven todas las candidatas.
    """

    # (tipo, familia, número de chorros, ns mínimo, ns máximo, H mínimo, H máximo); None = sin límite
    tablaTipos = (
        ("Ossberger (Michell-Banki)", "Ossberger", None, 10, 200, 1, 200),
        ("Pelton con 1 inyector", "Pelton", 1, 10, 35, 100, 400),
        ("Pelton con 2 inyectores", "Pelton", 2, 26, 50, 100, 800),
        ("Pelton con 4 inyectores", "Pelton", 4, 51, 72, 100, 400),
        ("Francis muy lenta", "Francis", None, 58, 70, 200, 400),
        ("Francis lenta", "Francis", None, 70, 120, 100, 200),
        ("Francis media", "Francis", None, 120, 200, 50, 100),
        ("Francis rápida", "Francis", None, 200, 300, 25, 50),
        ("Francis muy rápida", "Francis", None, 300, 450, 15, 25),
        ("Kaplan lenta", "Kaplan", None, 270, 500, 15, 50),
        ("Kaplan rápida", "Kaplan", None, 500, 800, 5, 15),
        ("Kaplan muy rápida", "Kaplan", None, 800, 1100, None, 5),
    )

    # Sección 5.2 (solo referencia): número de álabes y Di/De de la Kaplan según el salto
    kaplanPorSalto = (
        # (H m, z mínimo, z máximo, Di/De)
        (5, 3, 3, 0.30),
        (20, 4, 4, 0.40),
        (40, 5, 5, 0.50),
        (50, 6, 6, 0.55),
        (60, 8, 8, 0.60),
        (70, 8, 10, 0.70),
    )

    @classmethod
    def tablaTiposDataFrame(cls) -> pl.DataFrame:
        return pl.DataFrame(
            [
                {"Tipo": t, "Familia": f, "NumeroChorros": c, "nsMinimo": a, "nsMaximo": b, "SaltoMinimo_m": hMin, "SaltoMaximo_m": hMax}
                for t, f, c, a, b, hMin, hMax in cls.tablaTipos
            ],
            schema_overrides={"NumeroChorros": pl.Int64, "SaltoMinimo_m": pl.Float64, "SaltoMaximo_m": pl.Float64},
        )

    @classmethod
    def candidatas(cls, velocidadEspecifica: float, alturaNeta: float) -> pl.DataFrame:
        """Tipos cuyo rango de ns contiene la velocidad específica, con la advertencia por salto."""
        if velocidadEspecifica <= 0 or alturaNeta <= 0:
            raise ValueError("La velocidad específica y la altura neta deben ser positivas.")
        filas = []
        for tipo, familia, chorros, nsMin, nsMax, hMin, hMax in cls.tablaTipos:
            if not nsMin <= velocidadEspecifica <= nsMax:
                continue
            advertencia = ""
            if hMin is not None and alturaNeta < hMin:
                advertencia = f"El salto ({alturaNeta:.1f} m) está por debajo del rango del tipo ({hMin:g} a {hMax:g} m)."
            elif hMax is not None and alturaNeta > hMax:
                limiteInferior = f"{hMin:g} a " if hMin is not None else "hasta "
                advertencia = f"El salto ({alturaNeta:.1f} m) supera el rango del tipo ({limiteInferior}{hMax:g} m)."
            filas.append(
                {"Tipo": tipo, "Familia": familia, "NumeroChorros": chorros, "nsMinimo": nsMin, "nsMaximo": nsMax,
                 "SaltoMinimo_m": hMin, "SaltoMaximo_m": hMax, "DentroRangoSalto": advertencia == "", "Advertencia": advertencia}
            )
        esquema = {"NumeroChorros": pl.Int64, "SaltoMinimo_m": pl.Float64, "SaltoMaximo_m": pl.Float64}
        if not filas:
            return cls.tablaTiposDataFrame().clear().with_columns(
                pl.lit(True).alias("DentroRangoSalto"), pl.lit("").alias("Advertencia")
            )
        return pl.DataFrame(filas, schema_overrides=esquema)

    @classmethod
    def referenciaKaplanPorSalto(cls, alturaNeta: float) -> dict:
        """z y Di/De de la tabla por salto (sección 5.2), interpolados; solo como referencia."""
        saltos = np.array([fila[0] for fila in cls.kaplanPorSalto], dtype=float)
        zMedio = np.array([(fila[1] + fila[2]) / 2 for fila in cls.kaplanPorSalto])
        relacion = np.array([fila[3] for fila in cls.kaplanPorSalto])
        return {
            "numeroAlabes": float(np.interp(alturaNeta, saltos, zMedio)),
            "relacionDiametros": float(np.interp(alturaNeta, saltos, relacion)),
            "fueraDeTabla": not saltos[0] <= alturaNeta <= saltos[-1],
        }
