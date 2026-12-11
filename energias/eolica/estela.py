"""Efecto estela con el modelo de Jensen (Katić et al.) y disposiciones de parque (sección 7 de la metodología).

Déficit con el denominador corregido (1 + 2·k_w·x/D)² (corrección nº 9), fracción del rotor dentro de
la estela por intersección de círculos y combinación por suma cuadrática (corrección nº 11).
Coordenadas en el sistema del viento: x a favor del viento, y transversal.
"""
import math

import numpy as np
import polars as pl


class ModeloJensen:
    """Estela de una turbina: k_w, diámetro de la estela y déficit de velocidad."""

    def __init__(self, diametro: float, alturaBuje: float, rugosidad: float, coeficienteEmpuje: float = 0.88, constanteDecaimiento: float = None):
        if diametro <= 0:
            raise ValueError("El diámetro del rotor debe ser positivo.")
        if rugosidad <= 0 or alturaBuje <= rugosidad:
            raise ValueError("La altura del buje debe superar la longitud de rugosidad z₀ (> 0).")
        if not 0 < coeficienteEmpuje < 1:
            raise ValueError("El coeficiente de empuje C_T debe estar en (0, 1).")
        self.diametro = diametro
        self.coeficienteEmpuje = coeficienteEmpuje
        self.constanteDecaimiento = constanteDecaimiento if constanteDecaimiento is not None else 0.5 / math.log(alturaBuje / rugosidad)

    def diametroEstela(self, distancia):
        """D_w(x) = D + 2·k_w·x."""
        return self.diametro + 2 * self.constanteDecaimiento * np.asarray(distancia, dtype=float)

    def deficit(self, distancia):
        """δ(x) = (1 − √(1 − C_T)) / (1 + 2·k_w·x/D)²."""
        return (1 - math.sqrt(1 - self.coeficienteEmpuje)) / (1 + 2 * self.constanteDecaimiento * np.asarray(distancia, dtype=float) / self.diametro) ** 2

    @staticmethod
    def fraccionArea(radioEstela: float, radioRotor: float, separacion: float) -> float:
        """Fracción del área del rotor (radio R) dentro de la estela (radio r_w) con centros a la distancia dy."""
        r, R, d = radioEstela, radioRotor, abs(separacion)
        if d >= r + R:
            return 0.0
        if d <= r - R:
            return 1.0
        if d <= R - r:  # la estela es más pequeña que el rotor y cabe dentro de él
            return (r / R) ** 2
        alfa = math.acos(max(-1.0, min(1.0, (d**2 + r**2 - R**2) / (2 * d * r))))
        beta = math.acos(max(-1.0, min(1.0, (d**2 + R**2 - r**2) / (2 * d * R))))
        interseccion = r**2 * alfa + R**2 * beta - 0.5 * math.sqrt(max(0.0, (-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R)))
        return interseccion / (math.pi * R**2)

    def deficits(self, coordenadas) -> np.ndarray:
        """δ_j de cada turbina: suma cuadrática de los déficits parciales de las turbinas aguas arriba."""
        xy = np.asarray(coordenadas, dtype=float)
        if xy.ndim != 2 or xy.shape[1] != 2:
            raise ValueError("Las coordenadas deben ser pares (x, y) en metros.")
        radio = self.diametro / 2
        resultado = np.zeros(len(xy))
        for j, (xj, yj) in enumerate(xy):
            parciales = []
            for i, (xi, yi) in enumerate(xy):
                distancia = xj - xi
                if i == j or distancia <= 0:
                    continue
                fraccion = self.fraccionArea(float(self.diametroEstela(distancia)) / 2, radio, yj - yi)
                if fraccion > 0:
                    parciales.append(float(self.deficit(distancia)) * fraccion)
            resultado[j] = math.sqrt(sum(p**2 for p in parciales))
        return resultado


class DisposicionParque:
    """Coordenadas de las turbinas en el sistema del viento (sección 7.1)."""

    tipos = ("paralelas", "tresbolillo")
    separacionLongitudinalMinima = 5.0
    separacionTransversalMinima = 3.0

    @classmethod
    def generar(cls, tipo: str, filas: int, porFila: int, separacionLongitudinal: float, separacionTransversal: float) -> np.ndarray:
        """Filas perpendiculares al viento; en tresbolillo las filas impares se desplazan media separación transversal."""
        if tipo not in cls.tipos:
            raise ValueError(f"Disposición '{tipo}' no válida. Opciones: paralelas o tresbolillo.")
        if filas < 1 or porFila < 1:
            raise ValueError("El número de filas y de turbinas por fila debe ser al menos 1.")
        if separacionLongitudinal <= 0 or separacionTransversal <= 0:
            raise ValueError("Las separaciones deben ser positivas.")
        coordenadas = []
        for fila in range(filas):
            desplazamiento = separacionTransversal / 2 if (tipo == "tresbolillo" and fila % 2 == 1) else 0.0
            for posicion in range(porFila):
                coordenadas.append((fila * separacionLongitudinal, posicion * separacionTransversal + desplazamiento))
        return np.array(coordenadas)

    @classmethod
    def advertenciasSeparacion(cls, separacionLongitudinal: float, separacionTransversal: float, diametro: float) -> list:
        advertencias = []
        if separacionLongitudinal < cls.separacionLongitudinalMinima * diametro:
            advertencias.append(f"La separación longitudinal ({separacionLongitudinal / diametro:.1f}D) es menor que 5D.")
        if separacionTransversal < cls.separacionTransversalMinima * diametro:
            advertencias.append(f"La separación transversal ({separacionTransversal / diametro:.1f}D) es menor que 3D.")
        return advertencias

    @staticmethod
    def desdeGeograficas(coordenadasEsteNorte, direccionMeteorologica: float) -> np.ndarray:
        """Rota coordenadas (este, norte) para que x apunte hacia donde va el viento (θ_m + 180°)."""
        en = np.asarray(coordenadasEsteNorte, dtype=float)
        haciaDonde = math.radians((direccionMeteorologica + 180) % 360)
        eje = np.array([math.sin(haciaDonde), math.cos(haciaDonde)])          # x: a favor del viento
        transversal = np.array([math.cos(haciaDonde), -math.sin(haciaDonde)])  # y: a la derecha del viento
        return np.column_stack([en @ eje, en @ transversal])


class ParqueEolico:
    """Energía de un parque con estela (sección 7.4)."""

    def __init__(self, modelo: ModeloJensen, coordenadas):
        self.modelo = modelo
        self.coordenadas = np.asarray(coordenadas, dtype=float)
        self.deficitsTurbinas = modelo.deficits(self.coordenadas)

    def calcular(self, energiaPorDeficit) -> dict:
        """energiaPorDeficit: función δ → energía de una turbina (Wh/año). Devuelve E_j, E_parque, E_libre y pérdidas."""
        energiaLibre = energiaPorDeficit(0.0)
        energias = np.array([energiaPorDeficit(float(d)) for d in self.deficitsTurbinas])
        numero = len(self.coordenadas)
        total = float(energias.sum())
        return {
            "deficits": self.deficitsTurbinas,
            "energias_Wh": energias,
            "energiaParque_Wh": total,
            "energiaLibre_Wh": numero * energiaLibre,
            "perdidasEstela": 1 - total / (numero * energiaLibre) if energiaLibre > 0 else 0.0,
            "tabla": pl.DataFrame({
                "Turbina": list(range(1, numero + 1)),
                "x_m": self.coordenadas[:, 0], "y_m": self.coordenadas[:, 1],
                "Deficit": self.deficitsTurbinas, "Energia_MWh": energias / 1e6,
            }),
        }
