"""Pruebas de energias.hidraulica.turbinaKaplan con la hoja «Kaplan» (central de Aschach, sección 9.1)."""
import pytest

from energias.hidraulica.seleccionTurbina import VelocidadEspecifica
from energias.hidraulica.turbinaKaplan import TurbinaKaplan

toleranciaRelativa = 1e-9
potenciaAschachKW = 100_000 * VelocidadEspecifica.vatiosPorCV / 1000  # 100.000 CV = 73.549,875 kW


def test_reproduceElExcel():
    """Coeficientes del Excel como entradas: Ca² = 0,26, η = 0,94, z = 6."""
    resultado = TurbinaKaplan(
        alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2, relacionDiametros=0.4,
        rendimiento=0.94, coeficienteDescarga2=0.26, numeroAlabes=6,
    ).calcular()
    esperado = {
        "velocidadEspecifica": 602.5412912265951,
        "velocidadAxial": 9.448333186335038,
        "caudal": 455.7713579282972,
        "diametroInterior": 3.420356089585046,
        "diametroExterior": 8.550890223962613,
    }
    for clave, valor in esperado.items():
        assert resultado[clave] == pytest.approx(valor, rel=toleranciaRelativa), clave
    assert resultado["fuenteCoeficientes"]["coeficienteDescarga2"] == "entrada"


def test_conElGraficoDeAguera():
    """Fórmulas digitalizadas (sección 10.3): z = 5,785 → 6; Ca² = 0,27291; η* = 0,9423; Q = 454,64 m³/s;
    va = 9,680 m/s; De = 8,437 m; Di = 3,375 m (tolerancia 1e-3)."""
    resultado = TurbinaKaplan(alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2).calcular()
    assert resultado["grafico"]["numeroAlabesContinuo"] == pytest.approx(5.785, abs=1e-3)
    assert resultado["numeroAlabes"] == 6
    assert resultado["coeficienteDescarga2"] == pytest.approx(0.27291, abs=1e-5)
    assert resultado["rendimiento"] == pytest.approx(0.9423, abs=1e-4)
    assert resultado["caudal"] == pytest.approx(454.64, rel=1e-3)
    assert resultado["velocidadAxial"] == pytest.approx(9.680, rel=1e-3)
    assert resultado["diametroExterior"] == pytest.approx(8.437, rel=1e-3)
    assert resultado["diametroInterior"] == pytest.approx(3.375, rel=1e-3)
    assert resultado["fuenteCoeficientes"]["rendimiento"] == "Agüera Soriano (2001)"


def test_velocidadEspecificaAdimensional():
    """Sección 4.3, punto 2: Ωs ≈ 3,12."""
    resultado = TurbinaKaplan(alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2).calcular()
    assert resultado["velocidadEspecificaAdimensional"] == pytest.approx(3.12, abs=0.005)


def test_referenciaPorSalto():
    """Sección 4.3, punto 6: con H = 17,5 m la tabla por salto da z ≈ 3,8 y Di/De ≈ 0,38."""
    resultado = TurbinaKaplan(alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2).calcular()
    assert resultado["referenciaPorSalto"]["numeroAlabes"] == pytest.approx(3.83, abs=0.01)
    assert resultado["referenciaPorSalto"]["relacionDiametros"] == pytest.approx(0.383, abs=1e-3)


def test_velocidadSincronica50Hz():
    """n = 68,2 rpm es sincrónica a 50 Hz con 44 pares de polos (68,18 rpm, dentro de 0,1 %); a 60 Hz no."""
    a50 = TurbinaKaplan(alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2, frecuenciaRed=50).calcular()
    assert a50["velocidadSincronica"]["paresPolos"] == 44
    assert a50["velocidadSincronica"]["esSincronica"]
    assert a50["advertencias"] == []
    a60 = TurbinaKaplan(alturaNeta=17.5, potenciaKW=potenciaAschachKW, velocidadGiro=68.2, frecuenciaRed=60).calcular()
    assert any("60 Hz" in advertencia for advertencia in a60["advertencias"])


def test_fueraDelRangoDelGraficoAdvierte():
    resultado = TurbinaKaplan(alturaNeta=60, potenciaKW=5000, velocidadGiro=300).calcular()
    assert resultado["velocidadEspecifica"] < 400
    assert any("fuera del rango" in a for a in resultado["advertencias"])


@pytest.mark.parametrize(
    "parametros",
    [{"alturaNeta": 0}, {"relacionDiametros": 1}, {"rendimiento": 1.2}, {"coeficienteDescarga2": 0}, {"numeroAlabes": 1}],
)
def test_validaciones(parametros):
    datos = {"alturaNeta": 17.5, "potenciaKW": potenciaAschachKW, "velocidadGiro": 68.2, **parametros}
    with pytest.raises(ValueError):
        TurbinaKaplan(**datos)
