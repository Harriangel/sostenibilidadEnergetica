"""Regresión del módulo 3 (tubería forzada) y de Colebrook con los valores de referencia de la v3.0.0."""
import math

import pytest

from energias.hidraulica.disenoTuberiaForzada import DisenoTuberiaForzada

toleranciaRelativa = 1e-9


def test_diametroEconomicoTolerancia5Porciento():
    tuberia = DisenoTuberiaForzada(rugosidadMm=0.2, eficienciaGlobal=0.9)
    iteracion = tuberia.iterarDiametro(0.5)
    assert iteracion["converge"]
    assert iteracion["iteraciones"] == 3
    assert iteracion["resultado"]["diametro"] == pytest.approx(0.8342021876785625, rel=toleranciaRelativa)


def test_diametroEconomicoConvergido():
    tuberia = DisenoTuberiaForzada(rugosidadMm=0.2, eficienciaGlobal=0.9, tolerancia=1e-9)
    resultado = tuberia.iterarDiametro(0.5)["resultado"]
    assert resultado["diametro"] == pytest.approx(0.829721252601844, rel=toleranciaRelativa)
    assert resultado["factorFriccion"] == pytest.approx(0.015330366062117984, rel=toleranciaRelativa)


def test_colebrook():
    factor = DisenoTuberiaForzada.friccionColebrook(250000, 0.002)
    assert factor == pytest.approx(0.024139763482553166, rel=toleranciaRelativa)


def test_alturaNetaPeltonV2():
    """Hoja Pelton_V2 (docs/especificaciones/hidraulica/turbinas, §2): D = 1,1 m, v = 5 m/s, L = 630 m,
    ε = 0,2 mm, Hb = 400 m, g = 9,8."""
    tuberia = DisenoTuberiaForzada(rugosidadMm=0.2, gravedad=9.8)
    caudal = DisenoTuberiaForzada.caudalDesdeVelocidad(5, 1.1)
    resultado = tuberia.calcularAlturaNeta(caudal, diametro=1.1, longitud=630, saltoBruto=400)
    assert caudal == pytest.approx(4.75166, abs=1e-5)
    assert resultado["reynolds"] == pytest.approx(5_500_000, rel=toleranciaRelativa)
    assert resultado["factorFriccion"] == pytest.approx(0.013677006332060492, rel=toleranciaRelativa)
    assert resultado["perdidaFriccion"] == pytest.approx(9.991319560758475, rel=toleranciaRelativa)
    assert resultado["alturaNeta"] == pytest.approx(390.0086804392415, rel=toleranciaRelativa)


def test_alturaNetaFormaPorCaudal():
    """hf por velocidad y por caudal (f·8LQ²/(gπ²D⁵)) coinciden."""
    tuberia = DisenoTuberiaForzada(rugosidadMm=0.2)
    resultado = tuberia.calcularAlturaNeta(2.0, diametro=0.8, longitud=300, saltoBruto=120)
    porCaudal = resultado["factorFriccion"] * 8 * 300 * 2.0**2 / (9.8 * math.pi**2 * 0.8**5)
    assert resultado["perdidaFriccion"] == pytest.approx(porCaudal, rel=toleranciaRelativa)


@pytest.mark.parametrize("parametros", [{"caudal": 0}, {"diametro": -1}, {"longitud": 0}, {"saltoBruto": 0}])
def test_alturaNetaValidaciones(parametros):
    datos = {"caudal": 1.0, "diametro": 0.8, "longitud": 300, "saltoBruto": 120, **parametros}
    with pytest.raises(ValueError):
        DisenoTuberiaForzada(rugosidadMm=0.2).calcularAlturaNeta(**datos)


def test_perdidaMayorQueElSalto():
    with pytest.raises(ValueError, match="salto bruto"):
        DisenoTuberiaForzada(rugosidadMm=0.2).calcularAlturaNeta(5.0, diametro=0.3, longitud=2000, saltoBruto=50)
