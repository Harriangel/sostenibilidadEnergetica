"""Pruebas de energias.hidraulica.seleccionTurbina y energias.hidraulica.curvasAguera (secciones 5 y 10)."""
import pytest

from energias.hidraulica.curvasAguera import CurvasDisenoAguera
from energias.hidraulica.seleccionTurbina import SeleccionTurbina, VelocidadEspecifica, VelocidadSincronica


def test_velocidadEspecifica():
    assert VelocidadEspecifica.calcular(68.2, 73549.875, 17.5) == pytest.approx(602.5412912265951, rel=1e-9)
    with pytest.raises(ValueError):
        VelocidadEspecifica.calcular(0, 100, 10)


@pytest.mark.parametrize(
    "ns, salto, tipos, conAdvertencia",
    [
        (28.7, 200, ["Ossberger (Michell-Banki)", "Pelton con 1 inyector", "Pelton con 2 inyectores"], []),
        (43.5, 390, ["Ossberger (Michell-Banki)", "Pelton con 2 inyectores"], ["Ossberger (Michell-Banki)"]),
        (148.0, 40.5, ["Ossberger (Michell-Banki)", "Francis media"], ["Francis media"]),
        (602.5, 17.5, ["Kaplan rápida"], ["Kaplan rápida"]),
    ],
)
def test_candidatasDeLaEspecificacion(ns, salto, tipos, conAdvertencia):
    """Casos de la sección 5.1: selección por ns con advertencia por salto."""
    df = SeleccionTurbina.candidatas(ns, salto)
    assert df["Tipo"].to_list() == tipos
    assert df.filter(~df["DentroRangoSalto"])["Tipo"].to_list() == conAdvertencia


def test_sinCandidatas():
    df = SeleccionTurbina.candidatas(2000, 3)
    assert df.height == 0
    assert "Advertencia" in df.columns


def test_tablaTipos():
    assert SeleccionTurbina.tablaTiposDataFrame().height == 12


def test_velocidadSincronica():
    assert VelocidadSincronica.calcular(60, 6) == 600
    cercana = VelocidadSincronica.cercana(610, 60)
    assert (cercana["paresPolos"], cercana["velocidadSincronica"]) == (6, 600)
    with pytest.raises(ValueError):
        VelocidadSincronica.calcular(60, 0)


def test_curvasKaplan():
    relaciones = CurvasDisenoAguera.relacionesKaplan(602.5412912265951)
    assert relaciones["numeroAlabesContinuo"] == pytest.approx(9.4 - 0.006 * 602.5412912265951)
    assert relaciones["coeficienteDescarga2"] == pytest.approx(0.056 + 0.00036 * 602.5412912265951)
    assert relaciones["advertencias"] == []
    assert CurvasDisenoAguera.evaluar("alabesHelice", 400) == pytest.approx(7.0)
    assert CurvasDisenoAguera.evaluar("Ca2Helice", 900) == pytest.approx(0.38)


def test_curvasFrancisYPelton():
    assert CurvasDisenoAguera.valor("rendimientoFrancis", 148)["dentroRango"]
    fuera = CurvasDisenoAguera.valor("rendimientoFrancis", 30)
    assert not fuera["dentroRango"] and "extrapolación" in fuera["advertencia"]
    assert CurvasDisenoAguera.evaluar("rendimientoPelton", 28.0) == pytest.approx(0.88)
    assert CurvasDisenoAguera.relacionesFrancis(148).height == 8


def test_curvaInvalida():
    with pytest.raises(ValueError):
        CurvasDisenoAguera.valor("noExiste", 100)


def test_tablaCurva():
    tabla = CurvasDisenoAguera.tablaCurva("rendimientoHelice")
    assert tabla["ns"].min() == pytest.approx(404.6)
    assert tabla["ns"].max() == pytest.approx(894.2)
