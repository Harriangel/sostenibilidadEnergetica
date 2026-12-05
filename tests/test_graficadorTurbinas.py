"""Pruebas de energias.hidraulica.graficadorTurbinas."""
import pytest
from matplotlib.figure import Figure

from energias.hidraulica.graficadorTurbinas import GraficadorTurbinas
from energias.hidraulica.turbinaFrancis import TurbinaFrancis
from energias.hidraulica.turbinaPelton import TurbinaPelton


def test_figuraSeleccion():
    fig = GraficadorTurbinas().crearFiguraSeleccion(43.5, 390)
    barras = fig.axes[0].patches
    assert len(barras) == 12
    assert sum(barra.get_alpha() > 0.5 for barra in barras) == 2  # Ossberger y Pelton con 2 inyectores


@pytest.mark.parametrize("ns, familia", [(602.5, "Kaplan"), (148, "Francis"), (25, "Pelton"), (25, None)])
def test_figuraCurvasAguera(ns, familia):
    assert isinstance(GraficadorTurbinas().crearFiguraCurvasAguera(ns, familia), Figure)


def test_figurasTriangulos(tmp_path):
    graficador = GraficadorTurbinas(tmp_path / "outputs" / "hidraulica")
    pelton = graficador.crearFiguraTriangulosPelton(TurbinaPelton(200, 600, 0.97, diametroRodete=0.83).calcular())
    francis = graficador.crearFiguraTriangulosFrancis(TurbinaFrancis(0.38, 0.26, 0.06, 0.18, 186, 950).calcular())
    assert len(pelton.axes) == 2 and len(francis.axes) == 2
    rutas = graficador.guardarFigura(pelton, "triangulosPelton")
    assert [ruta.name for ruta in rutas] == ["triangulosPelton.png", "triangulosPelton.svg"]
    with pytest.raises(ValueError):
        GraficadorTurbinas().guardarFigura(pelton, "sinCarpeta")
