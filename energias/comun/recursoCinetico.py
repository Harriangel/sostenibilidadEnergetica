"""Recurso cinético (viento y corrientes): estadísticos, Weibull, discretización, turbina y energía anual.

Implementa las secciones 4 a 6 de docs/especificaciones/vientoCorrientes/
Metodologia_caracterizacion_velocidad_viento_agua.md con las correcciones de
especificacionPlataforma.md (sección 2). Unidades del SI: m, m/s, kg/m³, W, Wh.
Sin scipy: la máxima verosimilitud de Weibull se resuelve con numpy y Γ con math.gamma.
"""
import math

import numpy as np
import polars as pl

LIMITE_BETZ = 16 / 27
HORAS_ANIO = 8760


# ----------------------------------------------------------------------
# Direcciones
# ----------------------------------------------------------------------
def mediaVectorialAngulos(angulosGrados) -> float:
    """Dirección media de vectores unitarios (350° y 10° dan 0°), en [0, 360)."""
    radianes = np.radians(np.asarray(angulosGrados, dtype=float))
    return float((np.degrees(np.arctan2(np.mean(np.sin(radianes)), np.mean(np.cos(radianes)))) + 360) % 360)


def direccionVectorMedio(componenteEste, componenteNorte) -> float:
    """Dirección (hacia la que apunta) del vector medio, desde el norte en sentido horario."""
    return float((np.degrees(np.arctan2(np.mean(componenteEste), np.mean(componenteNorte))) + 360) % 360)


class RosaDirecciones:
    """Frecuencia del tiempo por sector de dirección y clase de velocidad, con sectores centrados."""

    nombresOchoRumbos = ("N", "NE", "E", "SE", "S", "SO", "O", "NO")

    def __init__(self, numeroSectores: int, clasesVelocidad: tuple):
        if numeroSectores < 4:
            raise ValueError("La rosa necesita al menos 4 sectores.")
        if list(clasesVelocidad) != sorted(clasesVelocidad) or len(clasesVelocidad) < 1:
            raise ValueError("Los límites de las clases de velocidad deben estar en orden creciente.")
        self.numeroSectores = numeroSectores
        self.anchoSector = 360 / numeroSectores
        self.clasesVelocidad = tuple(float(c) for c in clasesVelocidad)

    def sectorDe(self, direccion) -> np.ndarray:
        """Índice del sector (0 = centrado en el norte)."""
        return (np.floor((np.asarray(direccion, dtype=float) + self.anchoSector / 2) / self.anchoSector) % self.numeroSectores).astype(int)

    def etiquetasClases(self) -> list:
        limites = self.clasesVelocidad
        etiquetas = [f"< {limites[0]:g}"]
        etiquetas += [f"{a:g}–{b:g}" for a, b in zip(limites[:-1], limites[1:])]
        etiquetas.append(f"≥ {limites[-1]:g}")
        return etiquetas

    def calcular(self, direccion, velocidad) -> pl.DataFrame:
        """Porcentaje del tiempo por sector (filas) y clase de velocidad (columnas), y el total por sector."""
        direccion = np.asarray(direccion, dtype=float)
        velocidad = np.asarray(velocidad, dtype=float)
        if direccion.shape != velocidad.shape or direccion.size == 0:
            raise ValueError("La dirección y la velocidad deben tener el mismo número de registros (al menos uno).")
        sectores = self.sectorDe(direccion)
        clases = np.digitize(velocidad, self.clasesVelocidad)
        tabla = np.zeros((self.numeroSectores, len(self.clasesVelocidad) + 1))
        np.add.at(tabla, (sectores, clases), 1)
        tabla = 100 * tabla / direccion.size
        datos = {"Sector": list(range(self.numeroSectores)), "Centro_grados": [i * self.anchoSector for i in range(self.numeroSectores)]}
        for j, etiqueta in enumerate(self.etiquetasClases()):
            datos[etiqueta] = tabla[:, j]
        datos["Total_pct"] = tabla.sum(axis=1)
        return pl.DataFrame(datos)

    @staticmethod
    def predominante(dfRosa: pl.DataFrame) -> dict:
        fila = dfRosa.sort("Total_pct", descending=True).row(0, named=True)
        return {"sector": fila["Sector"], "direccion": fila["Centro_grados"], "porcentaje": fila["Total_pct"]}


# ----------------------------------------------------------------------
# Estadísticos y potencia teórica (sección 4)
# ----------------------------------------------------------------------
class EstadisticaVelocidad:
    """Filtro IQR, estadísticos de la velocidad y densidades de potencia."""

    @staticmethod
    def filtroIqr(velocidad) -> dict:
        """{'conservar' (máscara), 'limiteInferior', 'limiteSuperior', 'eliminados'} con Q1 − 1,5·RIC ≤ v ≤ Q3 + 1,5·RIC."""
        velocidad = np.asarray(velocidad, dtype=float)
        q1, q3 = np.percentile(velocidad, [25, 75])
        ric = q3 - q1
        inferior, superior = q1 - 1.5 * ric, q3 + 1.5 * ric
        conservar = (velocidad >= inferior) & (velocidad <= superior)
        return {"conservar": conservar, "limiteInferior": float(inferior), "limiteSuperior": float(superior),
                "q1": float(q1), "q3": float(q3), "eliminados": int((~conservar).sum())}

    @staticmethod
    def calcular(velocidad, densidad: float, densidadSerie=None) -> dict:
        """Estadísticos y densidades de potencia (W/m²).

        densidad: ρ representativa (P_teo, P_W, P_R). densidadSerie: ρ de cada registro para P_real
        (si es None se usa la representativa).
        """
        v = np.asarray(velocidad, dtype=float)
        if v.size < 2:
            raise ValueError("Se necesitan al menos dos registros de velocidad.")
        if densidad <= 0:
            raise ValueError("La densidad debe ser positiva.")
        rhoSerie = np.full_like(v, densidad) if densidadSerie is None else np.asarray(densidadSerie, dtype=float)
        media = float(v.mean())
        sigma = float(v.std(ddof=1))
        potenciaTeorica = 0.5 * densidad * media**3
        potenciaReal = float(np.mean(0.5 * rhoSerie * v**3))
        factorEnergia = potenciaReal / potenciaTeorica
        p10, p50, p90 = np.percentile(v, [10, 50, 90])
        return {
            "numeroRegistros": int(v.size),
            "velocidadMedia": media,
            "desviacionEstandar": sigma,
            "intensidadTurbulencia": sigma / media,
            "percentil10": float(p10), "mediana": float(p50), "percentil90": float(p90),
            "velocidadMaxima": float(v.max()),
            "densidad": densidad,
            "densidadPotenciaTeorica": potenciaTeorica,
            "densidadPotenciaReal": potenciaReal,
            "factorEnergia": factorEnergia,
            "velocidadCubica": media * factorEnergia ** (1 / 3),
            "densidadPotenciaRayleigh": 0.5 * densidad * (6 / math.pi) * media**3,
        }


# ----------------------------------------------------------------------
# Distribuciones (sección 5)
# ----------------------------------------------------------------------
class DistribucionWeibull:
    """Weibull de forma k y escala c: f(v) = (k/c)·(v/c)^(k−1)·exp[−(v/c)^k]."""

    def __init__(self, forma: float, escala: float):
        if forma <= 0 or escala <= 0:
            raise ValueError("La forma k y la escala c de la Weibull deben ser positivas.")
        self.forma = forma
        self.escala = escala

    @staticmethod
    def formaMaximaVerosimilitud(velocidad) -> tuple:
        """(k, c_mle) por máxima verosimilitud con localización 0, sobre las velocidades positivas.

        Resuelve g(k) = Σ xᵏ·ln x / Σ xᵏ − 1/k − media(ln x) = 0 (creciente en k) por Newton con
        resguardo de bisección; los pesos xᵏ se escalan con el máximo para no desbordar.
        """
        x = np.asarray(velocidad, dtype=float)
        x = x[x > 0]
        if x.size < 2 or np.all(x == x[0]):
            raise ValueError("Se necesitan al menos dos velocidades positivas distintas para ajustar la Weibull.")
        lnX = np.log(x)
        mediaLn, maximoLn = lnX.mean(), lnX.max()

        def evaluar(k):
            pesos = np.exp(k * (lnX - maximoLn))
            suma, sumaLn, sumaLn2 = pesos.sum(), (pesos * lnX).sum(), (pesos * lnX**2).sum()
            g = sumaLn / suma - 1 / k - mediaLn
            dg = (sumaLn2 * suma - sumaLn**2) / suma**2 + 1 / k**2
            return g, dg

        bajo, alto = 1e-3, 200.0
        k = min(max(1.2 / np.std(lnX), bajo * 2), alto / 2)
        for _ in range(200):
            g, dg = evaluar(k)
            if g > 0:
                alto = k
            else:
                bajo = k
            nuevo = k - g / dg
            if not bajo < nuevo < alto:
                nuevo = (bajo + alto) / 2
            if abs(nuevo - k) <= 1e-13 * k:
                k = nuevo
                break
            k = nuevo
        escalaMle = float(np.exp(maximoLn) * np.mean(np.exp(k * (lnX - maximoLn))) ** (1 / k))
        return float(k), escalaMle

    @classmethod
    def ajustar(cls, velocidad, velocidadMedia: float = None) -> dict:
        """k por máxima verosimilitud y c = v̄ / Γ(1 + 1/k) con la velocidad media histórica (decisión de la actividad)."""
        v = np.asarray(velocidad, dtype=float)
        forma, escalaMle = cls.formaMaximaVerosimilitud(v)
        media = float(v.mean()) if velocidadMedia is None else velocidadMedia
        distribucion = cls(forma, media / math.gamma(1 + 1 / forma))
        return {
            "distribucion": distribucion,
            "forma": forma,
            "escala": distribucion.escala,
            "escalaMaximaVerosimilitud": escalaMle,
            "estadisticoKs": cls(forma, escalaMle).estadisticoKolmogorov(v),
        }

    def pdf(self, v):
        v = np.asarray(v, dtype=float)
        k, c = self.forma, self.escala
        with np.errstate(divide="ignore", invalid="ignore"):
            valor = (k / c) * (v / c) ** (k - 1) * np.exp(-((v / c) ** k))
        return np.where(v < 0, 0.0, valor)

    def cdf(self, v):
        v = np.asarray(v, dtype=float)
        return np.where(v < 0, 0.0, 1 - np.exp(-((np.maximum(v, 0) / self.escala) ** self.forma)))

    def percentil(self, probabilidad: float) -> float:
        if not 0 < probabilidad < 1:
            raise ValueError("La probabilidad del percentil debe estar en (0, 1).")
        return self.escala * (-math.log(1 - probabilidad)) ** (1 / self.forma)

    def densidadPotencia(self, densidad: float) -> float:
        """P_W/A = ½·ρ·c³·Γ(1 + 3/k)  [W/m²]."""
        return 0.5 * densidad * self.escala**3 * math.gamma(1 + 3 / self.forma)

    def factorEnergia(self) -> float:
        """Fe = Γ(1 + 3/k) / Γ(1 + 1/k)³."""
        return math.gamma(1 + 3 / self.forma) / math.gamma(1 + 1 / self.forma) ** 3

    def estadisticoKolmogorov(self, velocidad) -> float:
        """D = sup |F_empírica − F_Weibull| (diagnóstico interno)."""
        x = np.sort(np.asarray(velocidad, dtype=float))
        n = x.size
        F = self.cdf(x)
        indices = np.arange(1, n + 1)
        return float(max(np.max(indices / n - F), np.max(F - (indices - 1) / n)))


def pdfRayleigh(v, velocidadMedia: float):
    """f(v) = (π/2)·(v/v̄²)·exp[−(π/4)·(v/v̄)²] (solo ilustrativa)."""
    v = np.asarray(v, dtype=float)
    return np.where(v < 0, 0.0, (math.pi / 2) * (v / velocidadMedia**2) * np.exp(-(math.pi / 4) * (v / velocidadMedia) ** 2))


class Discretizacion:
    """Puntos v_i = i·Δv y probabilidades p_i = f(v_i)·Δv de una Weibull (sección 6.1, con la corrección A)."""

    probabilidadMaxima = 0.99999
    toleranciaSuma = 0.01
    maximoReducciones = 6

    @classmethod
    def calcular(cls, distribucion: DistribucionWeibull, velocidadMedia: float, fraccionMedia: float = 0.05) -> dict:
        """Δv = fracción · v̄; hasta el percentil 99,999 (siempre, también con velocidad de corte)."""
        if distribucion.forma < 1:
            raise ValueError(
                f"Con k = {distribucion.forma:.3f} < 1 la densidad de Weibull es infinita en v = 0 y la discretización no es válida."
            )
        if velocidadMedia <= 0 or fraccionMedia <= 0:
            raise ValueError("La velocidad media y la fracción del intervalo deben ser positivas.")
        velocidadMaxima = distribucion.percentil(cls.probabilidadMaxima)
        ancho = fraccionMedia * velocidadMedia
        for reduccion in range(cls.maximoReducciones + 1):
            puntos = np.arange(0, velocidadMaxima + 1e-12, ancho)
            probabilidades = distribucion.pdf(puntos) * ancho
            suma = float(probabilidades.sum())
            if abs(suma - 1) <= cls.toleranciaSuma:
                return {"velocidades": puntos, "probabilidades": probabilidades, "ancho": ancho,
                        "suma": suma, "velocidadMaxima": velocidadMaxima, "reducciones": reduccion}
            ancho /= 2
        raise ValueError(f"La discretización no cumple |Σp − 1| ≤ 0,01 tras {cls.maximoReducciones} reducciones de Δv (Σp = {suma:.4f}).")


# ----------------------------------------------------------------------
# Turbina y energía (secciones 2.1 y 6)
# ----------------------------------------------------------------------
class TurbinaCinetica:
    """Turbina de eje horizontal (eólica o de corriente) con curva de potencia genérica."""

    def __init__(
        self,
        diametro: float,
        velocidadArranque: float,
        velocidadNominal: float = None,
        potenciaNominal: float = None,
        velocidadCorte: float = None,
        coeficientePotencia: float = LIMITE_BETZ,
        disponibilidad: float = 1.0,
        numeroTurbinas: int = 1,
        coeficienteEmpuje: float = 0.88,
    ):
        """potenciaNominal en W. Si no se da, se calcula con la velocidad nominal: ½·ρ·A·Cp·v_nom³."""
        if diametro <= 0:
            raise ValueError("El diámetro del rotor debe ser positivo.")
        if not 0 < coeficientePotencia <= LIMITE_BETZ + 1e-12:
            raise ValueError(f"Cp debe estar en (0; 16/27 ≈ 0,593] (se recibió {coeficientePotencia}).")
        if velocidadArranque < 0:
            raise ValueError("La velocidad de arranque no puede ser negativa.")
        if velocidadNominal is None and potenciaNominal is None:
            raise ValueError("Se requiere la velocidad nominal o la potencia nominal.")
        if velocidadNominal is not None and velocidadNominal <= velocidadArranque:
            raise ValueError("La velocidad nominal debe superar la de arranque.")
        if potenciaNominal is not None and potenciaNominal <= 0:
            raise ValueError("La potencia nominal debe ser positiva.")
        limiteInferiorCorte = velocidadNominal if velocidadNominal is not None else velocidadArranque
        if velocidadCorte is not None and velocidadCorte <= limiteInferiorCorte:
            raise ValueError("La velocidad de corte debe superar la nominal (o la de arranque).")
        if not 0 < disponibilidad <= 1:
            raise ValueError("La disponibilidad debe estar en (0, 1].")
        if int(numeroTurbinas) != numeroTurbinas or numeroTurbinas < 1:
            raise ValueError("El número de turbinas debe ser un entero mayor o igual que 1.")
        if not 0 < coeficienteEmpuje < 1:
            raise ValueError("El coeficiente de empuje C_T debe estar en (0, 1).")
        self.diametro = diametro
        self.area = math.pi * diametro**2 / 4
        self.velocidadArranque = velocidadArranque
        self.velocidadNominal = velocidadNominal
        self.potenciaNominalDada = potenciaNominal
        self.velocidadCorte = velocidadCorte
        self.coeficientePotencia = coeficientePotencia
        self.disponibilidad = disponibilidad
        self.numeroTurbinas = int(numeroTurbinas)
        self.coeficienteEmpuje = coeficienteEmpuje

    @property
    def usaLimiteBetz(self) -> bool:
        return abs(self.coeficientePotencia - LIMITE_BETZ) < 1e-12

    def potenciaNominal(self, densidad: float) -> float:
        if self.potenciaNominalDada is not None:
            return self.potenciaNominalDada
        return 0.5 * densidad * self.area * self.coeficientePotencia * self.velocidadNominal**3

    def potencia(self, velocidad, densidad: float):
        """P(v) [W]: min(½·ρ·A·Cp·v³, P_nom), 0 bajo el arranque y desde el corte."""
        v = np.asarray(velocidad, dtype=float)
        p = np.minimum(0.5 * densidad * self.area * self.coeficientePotencia * v**3, self.potenciaNominal(densidad))
        p = np.where(v < self.velocidadArranque, 0.0, p)
        if self.velocidadCorte is not None:
            p = np.where(v >= self.velocidadCorte, 0.0, p)
        return p


class EnergiaAnual:
    """Energía anual de una turbina a partir de la distribución discretizada (sección 6.3)."""

    @staticmethod
    def calcular(turbina: TurbinaCinetica, densidad: float, discretizacion: dict, deficit: float = 0.0) -> dict:
        """Energía de UNA turbina con déficit de velocidad δ (estela); Wh/año y derivados."""
        if not 0 <= deficit < 1:
            raise ValueError("El déficit de velocidad debe estar en [0, 1).")
        v, p = discretizacion["velocidades"], discretizacion["probabilidades"]
        potencias = turbina.potencia(v * (1 - deficit), densidad)
        aportes = potencias * p
        energia = turbina.disponibilidad * HORAS_ANIO * float(aportes.sum())
        potenciaNominal = turbina.potenciaNominal(densidad)
        return {
            "energia_Wh": energia,
            "energiaPorArea_kWhm2": energia / (turbina.area * turbina.disponibilidad) / 1000,
            "potenciaMedia_W": energia / HORAS_ANIO,
            "potenciaNominal_W": potenciaNominal,
            "factorPlanta": energia / (potenciaNominal * HORAS_ANIO),
            "aportes_W": aportes,
        }

    @staticmethod
    def energiaSerie(turbina: TurbinaCinetica, densidad: float, velocidad, deficit: float = 0.0) -> float:
        """E_serie = Dsp · 8760 · media(P(v_t)) [Wh/año] (validación cruzada)."""
        return turbina.disponibilidad * HORAS_ANIO * float(np.mean(turbina.potencia(np.asarray(velocidad) * (1 - deficit), densidad)))
