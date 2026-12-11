"""Pruebas de energias.comun.recursoCinetico (metodología de viento y corrientes, secciones 4 a 6 y 11)."""
import math

import numpy as np
import pytest

from energias.comun.recursoCinetico import (
    LIMITE_BETZ, Discretizacion, DistribucionWeibull, EnergiaAnual, EstadisticaVelocidad, RosaDirecciones,
    TurbinaCinetica, direccionVectorMedio, mediaVectorialAngulos, pdfRayleigh,
)

velocidadEscuintla = np.array([6.87, 7.746667, 10.661667, 5.983333, 6.673333, 7.95, 9.071667, 6.061667, 8.951667,
                               11.448333, 6.258333, 7.246667, 8.153333, 9.486667, 7.0, 8.87, 10.283333, 4.43])


def test_mediaVectorial():
    media = mediaVectorialAngulos([350, 10])
    assert min(media, 360 - media) == pytest.approx(0, abs=1e-9)  # 350° y 10° dan 0°, no 180°
    assert mediaVectorialAngulos([80, 100]) == pytest.approx(90)
    assert direccionVectorMedio([1.0], [1.0]) == pytest.approx(45)


def test_filtroIqrEscuintla():
    filtro = EstadisticaVelocidad.filtroIqr(velocidadEscuintla)
    assert filtro["eliminados"] == 0
    assert filtro["limiteInferior"] == pytest.approx(3.2438, abs=1e-4)
    assert filtro["limiteSuperior"] == pytest.approx(12.5204, abs=1e-4)


def test_estadisticosConDensidadConstante():
    e = EstadisticaVelocidad.calcular([1.0, 2.0, 3.0], densidad=1.2)
    assert e["velocidadMedia"] == 2
    assert e["densidadPotenciaReal"] == pytest.approx(0.5 * 1.2 * (1 + 8 + 27) / 3)
    assert e["factorEnergia"] == pytest.approx(12 / 8)
    with pytest.raises(ValueError):
        EstadisticaVelocidad.calcular([1.0], densidad=1.2)


def test_weibullMaximaVerosimilitud():
    """Escuintla: k = 4,9077 (scipy da 4,907675; la implementación con numpy, 4,907693)."""
    forma, escalaMle = DistribucionWeibull.formaMaximaVerosimilitud(velocidadEscuintla)
    assert forma == pytest.approx(4.9077, rel=1e-3)
    assert escalaMle == pytest.approx(8.6678, rel=1e-3)
    ajuste = DistribucionWeibull.ajustar(velocidadEscuintla)
    assert ajuste["escala"] == pytest.approx(8.67071, rel=1e-3)
    assert 0 < ajuste["estadisticoKs"] < 0.3


def test_weibullRecuperaParametros():
    """Con una muestra grande de una Weibull conocida, el ajuste recupera k y c."""
    rng = np.random.default_rng(7)
    muestra = 9.0 * rng.weibull(2.3, 200_000)
    forma, escala = DistribucionWeibull.formaMaximaVerosimilitud(muestra)
    assert forma == pytest.approx(2.3, rel=0.01)
    assert escala == pytest.approx(9.0, rel=0.01)


def test_weibullPropiedades():
    w = DistribucionWeibull(2.0, 5.0)
    assert w.cdf(w.percentil(0.5)) == pytest.approx(0.5)
    assert w.factorEnergia() == pytest.approx(6 / math.pi)  # k = 2: Rayleigh
    x = np.linspace(0, 40, 40001)
    assert np.trapezoid(w.pdf(x), x) == pytest.approx(1, abs=1e-4)
    assert np.trapezoid(pdfRayleigh(x, 4.0), x) == pytest.approx(1, abs=1e-4)
    with pytest.raises(ValueError):
        DistribucionWeibull.formaMaximaVerosimilitud([3.0, 3.0, 3.0])


def test_discretizacion():
    w = DistribucionWeibull(4.9077, 8.67071)
    d = Discretizacion.calcular(w, 7.95259)
    assert d["ancho"] == pytest.approx(0.39763, rel=1e-4)
    assert abs(d["suma"] - 1) <= 0.01
    assert d["velocidadMaxima"] == pytest.approx(w.percentil(0.99999))


def test_discretizacionReduceElIntervalo():
    """Con un Δv inicial grueso (fracción 0,6) la suma se aleja de 1 y se reduce Δv."""
    d = Discretizacion.calcular(DistribucionWeibull(5.7, 1.05), 0.97, fraccionMedia=0.6)
    assert d["reducciones"] >= 1
    assert abs(d["suma"] - 1) <= 0.01


def test_discretizacionConMuchoVientoSobreElCorte():
    """Corrección A: aunque el 6 % del tiempo supere el corte, la discretización no falla."""
    d = Discretizacion.calcular(DistribucionWeibull(2.0, 12.0), 12.0 * math.gamma(1.5))
    assert abs(d["suma"] - 1) <= 0.01
    assert d["velocidadMaxima"] > 20


def test_discretizacionFormaMenorQueUno():
    with pytest.raises(ValueError, match="k"):
        Discretizacion.calcular(DistribucionWeibull(0.8, 5.0), 5.0)


def test_curvaDePotencia():
    t = TurbinaCinetica(diametro=3.0, velocidadArranque=0.69, velocidadNominal=1.5, coeficientePotencia=0.35)
    rho = 1023.6
    assert t.potenciaNominal(rho) / 1000 == pytest.approx(4.2734, rel=1e-4)
    p = t.potencia([0.5, 1.0, 1.5, 3.0], rho)
    assert p[0] == 0
    assert p[1] == pytest.approx(0.5 * rho * t.area * 0.35)
    assert p[2] == pytest.approx(t.potenciaNominal(rho)) and p[3] == pytest.approx(t.potenciaNominal(rho))
    betz = TurbinaCinetica(diametro=3.0, velocidadArranque=0.69, velocidadNominal=1.5)
    assert betz.usaLimiteBetz and betz.potenciaNominal(rho) / 1000 == pytest.approx(7.2354, rel=1e-4)
    conCorte = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22)
    assert conCorte.potencia([21.9, 22.0], 1.2)[1] == 0


@pytest.mark.parametrize(
    "parametros",
    [
        {"coeficientePotencia": 0.6}, {"diametro": 0}, {"velocidadNominal": None, "potenciaNominal": None},
        {"velocidadNominal": 0.5}, {"velocidadCorte": 1.0}, {"disponibilidad": 0}, {"numeroTurbinas": 0},
        {"coeficienteEmpuje": 1.0},
    ],
)
def test_validacionesTurbina(parametros):
    datos = {"diametro": 3.0, "velocidadArranque": 0.69, "velocidadNominal": 1.5, **parametros}
    with pytest.raises(ValueError):
        TurbinaCinetica(**datos)


def test_energiaYAportes():
    t = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22, disponibilidad=0.9)
    d = Discretizacion.calcular(DistribucionWeibull(4.9077, 8.67071), 7.95259)
    e = EnergiaAnual.calcular(t, 1.16506, d)
    assert e["aportes_W"].sum() * 0.9 * 8760 == pytest.approx(e["energia_Wh"])
    assert e["factorPlanta"] == pytest.approx(e["energia_Wh"] / (1.5e6 * 8760))
    assert e["energiaPorArea_kWhm2"] == pytest.approx(e["energia_Wh"] / (t.area * 0.9) / 1000)
    assert EnergiaAnual.calcular(t, 1.16506, d, deficit=0.22)["energia_Wh"] < e["energia_Wh"]
    with pytest.raises(ValueError):
        EnergiaAnual.calcular(t, 1.16506, d, deficit=1.0)


def test_rosaSumaCien():
    rng = np.random.default_rng(3)
    direccion, velocidad = rng.uniform(0, 360, 5000), rng.uniform(0, 15, 5000)
    rosa = RosaDirecciones(12, (3, 6, 9, 12))
    df = rosa.calcular(direccion, velocidad)
    assert df["Total_pct"].sum() == pytest.approx(100, abs=0.1)
    assert rosa.sectorDe([359, 0, 14.9, 15.0, 345]).tolist() == [0, 0, 0, 1, 0]
    assert RosaDirecciones(16, (0.4,)).sectorDe([11.24, 11.26]).tolist() == [0, 1]
