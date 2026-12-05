"""Regresión del módulo 1 (caudal de equipamiento) con los valores de referencia de la v3.0.0
(docs/contextoAplicativo.md, sección 7)."""
import pytest

from energias.hidraulica.analisisCaudalDiseno import AnalisisCaudalDiseno

toleranciaRelativa = 1e-9


@pytest.fixture(scope="module")
def casoConagua():
    analisis = AnalisisCaudalDiseno(
        fuente="CONAGUA",
        saltoNeto=150,
        tipoTurbina="Francis",
        eficienciaTotal=0.88,
        minDiasPorPeriodo=300,
    )
    return analisis, analisis.calcular()


@pytest.fixture(scope="module")
def casoIdeam():
    analisis = AnalisisCaudalDiseno(
        fuente="IDEAM",
        saltoNeto=10,
        tipoTurbina="Kaplan",
        eficienciaTurbina=0.85,
        eficienciaGenerador=0.95,
        minDiasPorPeriodo=300,
    )
    return analisis, analisis.calcular()


def test_conaguaCaudalYEnergiaMaxima(casoConagua):
    _, resultados = casoConagua
    maximo = resultados["maximo"]
    assert maximo["CaudalEquipamiento"] == pytest.approx(238.79333333333335, rel=toleranciaRelativa)
    assert maximo["EnergiaAnual_kWh"] == pytest.approx(1516526226.2599678, rel=toleranciaRelativa)


def test_conaguaPasoPeriodosYValoresQe(casoConagua):
    analisis, resultados = casoConagua
    dfResumen = resultados["dfResumenPeriodos"]
    assert analisis.calculadora.pasoQeUtilizado == 50
    assert dfResumen.filter(dfResumen["Incluido"]).height == 25
    assert dfResumen.height == 33
    assert resultados["dfEnergia"].height == 39


def test_ideamCaudalYEnergiaMaxima(casoIdeam):
    _, resultados = casoIdeam
    maximo = resultados["maximo"]
    assert maximo["CaudalEquipamiento"] == pytest.approx(3.4717000000000002, rel=toleranciaRelativa)
    assert maximo["EnergiaAnual_kWh"] == pytest.approx(1032428.0985059995, rel=toleranciaRelativa)


def test_ideamPasoPeriodosYValoresQe(casoIdeam):
    analisis, resultados = casoIdeam
    dfResumen = resultados["dfResumenPeriodos"]
    assert analisis.calculadora.pasoQeUtilizado == pytest.approx(0.1)
    assert dfResumen.filter(dfResumen["Incluido"]).height == 20
    assert dfResumen.height == 27
    assert resultados["dfEnergia"].height == 227


def test_carpetasDeLaTecnologia(casoConagua):
    analisis, _ = casoConagua
    assert analisis.rutaDatos.parent.parts[-2:] == ("data", "hidraulica")
    assert analisis.carpetaSalidas.parts[-2:] == ("outputs", "hidraulica")


def test_guardarResultadosCreaLaCarpeta(casoIdeam, tmp_path):
    analisis, resultados = casoIdeam
    carpetaOriginal = analisis.carpetaSalidas
    analisis.carpetaSalidas = tmp_path / "outputs" / "hidraulica"
    analisis.graficador.carpetaSalidas = analisis.carpetaSalidas
    try:
        figuras = analisis.crearFiguras(resultados)
        analisis.guardarResultados(resultados, figuras)
    finally:
        analisis.carpetaSalidas = carpetaOriginal
        analisis.graficador.carpetaSalidas = carpetaOriginal
    nombres = {ruta.name for ruta in (tmp_path / "outputs" / "hidraulica").iterdir()}
    assert {"caudalClasificadoPromedio.csv", "energiaAnualPorCaudalEquipamiento.csv",
            "energiaDiariaCaudalOptimo.csv", "energiaAnualVsCaudalEquipamiento.png",
            "energiaAnualVsCaudalEquipamiento.svg"} <= nombres


@pytest.mark.parametrize("nombre", ["Ossberger", "Ossberger (Michell-Banki)", "michell-banki"])
def test_ossbergerMichellBanki(nombre):
    from energias.hidraulica.calculadoraPotencia import CalculadoraPotencia

    assert CalculadoraPotencia(saltoNeto=10, tipoTurbina=nombre).factorK == 0.15
