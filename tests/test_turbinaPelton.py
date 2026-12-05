"""Pruebas de energias.hidraulica.turbinaPelton con las hojas «Pelton» y «Pelton_V2»
(docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md, sección 9.1)."""
import math

import pytest

from energias.hidraulica.disenoTuberiaForzada import DisenoTuberiaForzada
from energias.hidraulica.turbinaPelton import TurbinaPelton

toleranciaRelativa = 1e-9


@pytest.fixture(scope="module")
def hojaPelton():
    return TurbinaPelton(alturaNeta=200, velocidadGiro=600, coeficienteInyector=0.97, diametroRodete=0.83, gravedad=9.81).calcular()


@pytest.fixture(scope="module")
def hojaPeltonV2():
    """Encadena la tubería (hf, Hn) con la turbina, como la hoja Pelton_V2."""
    tuberia = DisenoTuberiaForzada(rugosidadMm=0.2, gravedad=9.8)
    alturaNeta = tuberia.calcularAlturaNeta(DisenoTuberiaForzada.caudalDesdeVelocidad(5, 1.1), 1.1, 630, 400)["alturaNeta"]
    return TurbinaPelton(
        alturaNeta=alturaNeta, velocidadGiro=500, coeficienteInyector=0.98, relacionVelocidades=0.46,
        caudal=4.7517, eficienciaGlobal=0.92, gravedad=9.8,
    ).calcular()


def test_hojaPelton(hojaPelton):
    esperado = {
        "velocidadTeorica": 62.6418390534633,
        "velocidadChorro": 60.7625838818594,
        "perdidaInyector": 11.82,
        "velocidadArrastre": 26.07521902479528,
        "anguloSalidaRelativo": 41.26032700200929,
        "velocidadSalida": 22.87566902925554,
        "perdidaSalida": 26.671571535985784,
        "alturaEuler": 161.5084284640142,
        "rendimientoHidraulico": 0.807542142320071,
    }
    for clave, valor in esperado.items():
        assert hojaPelton[clave] == pytest.approx(valor, rel=toleranciaRelativa), clave


def test_comprobacionesDeEuler(hojaPelton):
    """Con α2 = 90° las tres expresiones de Ht coinciden (sección 1.3)."""
    assert hojaPelton["alturaEulerComprobacion"] == pytest.approx(hojaPelton["alturaEuler"], rel=toleranciaRelativa)
    assert hojaPelton["alturaEulerSimplificada"] == pytest.approx(hojaPelton["alturaEuler"], rel=toleranciaRelativa)
    assert hojaPelton["rendimientoHidraulico"] == pytest.approx(2 * 0.97**2 * hojaPelton["relacionVelocidades"], rel=toleranciaRelativa)


def test_hojaPeltonAdvierteRelacionBaja(hojaPelton):
    assert hojaPelton["relacionVelocidades"] == pytest.approx(0.429, abs=1e-3)
    assert any("u/v1" in advertencia for advertencia in hojaPelton["advertencias"])


def test_hojaPeltonV2(hojaPeltonV2):
    esperado = {
        "potencia_W": 16708489.489537785,
        "velocidadChorro": 85.68232606085931,
        "velocidadArrastre": 39.413869987995284,
        "anguloSalidaRelativo": 31.586338096527918,
        "alturaEuler": 344.59918975833966,
        "rendimientoHidraulico": 0.8835679999999998,
        "diametroChorro": 0.2657259339111328,
        "diametroRodete": 1.5054989363929803,
    }
    for clave, valor in esperado.items():
        assert hojaPeltonV2[clave] == pytest.approx(valor, rel=toleranciaRelativa), clave
    assert hojaPeltonV2["numeroCucharas"] == 9
    assert hojaPeltonV2["anchoCuchara"] == pytest.approx(2.5 * 0.2657259339111328, rel=toleranciaRelativa)
    assert hojaPeltonV2["velocidadEspecifica"] == pytest.approx(43.5, abs=0.05)


def test_hojaPeltonV2Advertencias(hojaPeltonV2):
    """Un chorro con ns ≈ 43,5 da Dm/d ≈ 5,7 y la eficiencia global (0,92) supera la hidráulica (0,884)."""
    textos = " ".join(hojaPeltonV2["advertencias"])
    assert "Dm/d" in textos
    assert "eficiencia global" in textos


@pytest.mark.parametrize("chorros, nsPorChorro, diametro, relacion", [(1, 43.5, 0.266, 5.7), (2, 30.7, 0.188, 8.0), (4, 21.7, 0.133, 11.3), (6, 17.8, 0.108, 13.9)])
def test_variosChorros(chorros, nsPorChorro, diametro, relacion):
    """Tabla de la sección 2.3, punto 3."""
    resultado = TurbinaPelton(
        alturaNeta=390.0086804392415, velocidadGiro=500, coeficienteInyector=0.98, relacionVelocidades=0.46,
        caudal=4.7517, numeroChorros=chorros, eficienciaGlobal=0.92, gravedad=9.8,
    ).calcular()
    assert resultado["velocidadEspecificaPorChorro"] == pytest.approx(nsPorChorro, abs=0.05)
    assert resultado["diametroChorro"] == pytest.approx(diametro, abs=5e-4)
    assert resultado["relacionDiametros"] == pytest.approx(relacion, abs=0.05)


def test_velocidadSincronica():
    resultado = TurbinaPelton(alturaNeta=200, velocidadGiro=600, diametroRodete=0.83, frecuenciaRed=60).calcular()
    assert resultado["velocidadSincronica"]["esSincronica"]
    assert resultado["velocidadSincronica"]["paresPolos"] == 6
    resultado = TurbinaPelton(alturaNeta=200, velocidadGiro=610, diametroRodete=0.83, frecuenciaRed=60).calcular()
    assert any("sincrónica" in a for a in resultado["advertencias"])


def test_relacionMayorQueMedio():
    """u/v1 > 0,5: arccos > 1, sin β2 (sección 1.3)."""
    with pytest.raises(ValueError, match="0,5"):
        TurbinaPelton(alturaNeta=50, velocidadGiro=1500, diametroRodete=0.83).calcular()


@pytest.mark.parametrize(
    "parametros",
    [
        {"alturaNeta": 0},
        {"coeficienteInyector": 1.2},
        {"diametroRodete": None, "relacionVelocidades": None},
        {"diametroRodete": 0.83, "relacionVelocidades": 0.46},
        {"diametroRodete": None, "relacionVelocidades": 0.6},
        {"numeroChorros": 0},
        {"caudal": -1},
        {"eficienciaGlobal": 1.5},
    ],
)
def test_validaciones(parametros):
    datos = {"alturaNeta": 200, "velocidadGiro": 600, "diametroRodete": 0.83, **parametros}
    with pytest.raises(ValueError):
        TurbinaPelton(**datos)


def test_sinCaudalNoDimensionaElChorro(hojaPelton):
    assert "diametroChorro" not in hojaPelton
    assert math.isclose(hojaPelton["diametroRodete"], 0.83)
