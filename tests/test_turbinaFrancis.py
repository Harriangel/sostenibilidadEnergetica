"""Pruebas de energias.hidraulica.turbinaFrancis con la hoja «Francis» (sección 9.1)."""
import math

import pytest

from energias.hidraulica.turbinaFrancis import TurbinaFrancis

toleranciaRelativa = 1e-9


@pytest.fixture(scope="module")
def hojaFrancis():
    return TurbinaFrancis(
        diametroEntrada=0.38, diametroSalida=0.26, anchoEntrada=0.06, anchoSalida=0.18, potenciaKW=186,
        velocidadGiro=950, rendimientoHidraulico=0.9, rendimientoMecanico=0.98, gravedad=9.81,
    ).calcular()


def test_hojaFrancis(hojaFrancis):
    esperado = {
        "velocidadArrastreEntrada": 18.90191579909859,
        "velocidadArrastreSalida": 12.932889757277982,
        "alturaEuler": 36.42022638901252,
        "alturaNeta": 40.46691821001391,
        "caudal": 0.5312209817149255,
        "velocidadMeridianaEntrada": 7.416354834566645,
        "velocidadMeridianaSalida": 3.613095945045288,
        "anguloEntradaAbsoluto_rad": 0.37390283022665255,
        "anguloSalidaRelativo_rad": 0.2724268856580846,
    }
    for clave, valor in esperado.items():
        assert hojaFrancis[clave] == pytest.approx(valor, rel=toleranciaRelativa), clave


def test_angulosEnGrados(hojaFrancis):
    """Sección 3.3, punto 1: α1 = 21,4231° y β2 = 15,6089°."""
    assert hojaFrancis["anguloEntradaAbsoluto"] == pytest.approx(21.4231, abs=1e-4)
    assert hojaFrancis["anguloSalidaRelativo"] == pytest.approx(15.6089, abs=1e-4)


def test_triangulosCompletos(hojaFrancis):
    """Sección 3.3, punto 2: v1 = 20,30; w1 = 7,42; w2 = 13,43; v2 = 3,61 m/s; v2²/2g = 0,67 m; ns ≈ 148."""
    assert hojaFrancis["velocidadAbsolutaEntrada"] == pytest.approx(20.30, abs=0.005)
    assert hojaFrancis["velocidadRelativaEntrada"] == pytest.approx(7.42, abs=0.005)
    assert hojaFrancis["velocidadRelativaSalida"] == pytest.approx(13.43, abs=0.005)
    assert hojaFrancis["velocidadAbsolutaSalida"] == pytest.approx(3.61, abs=0.005)
    assert hojaFrancis["perdidaSalida"] == pytest.approx(0.67, abs=0.005)
    assert hojaFrancis["velocidadEspecifica"] == pytest.approx(148.0, abs=0.5)
    assert math.isclose(hojaFrancis["velocidadAbsolutaSalida"], hojaFrancis["velocidadMeridianaSalida"])


@pytest.mark.parametrize("parametros", [{"diametroEntrada": 0}, {"potenciaKW": -1}, {"rendimientoHidraulico": 0}, {"rendimientoMecanico": 1.1}])
def test_validaciones(parametros):
    datos = {"diametroEntrada": 0.38, "diametroSalida": 0.26, "anchoEntrada": 0.06, "anchoSalida": 0.18,
             "potenciaKW": 186, "velocidadGiro": 950, **parametros}
    with pytest.raises(ValueError):
        TurbinaFrancis(**datos)
