"""Pruebas de humo de la interfaz multipágina con streamlit.testing.v1.AppTest."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

carpetaInterfaz = Path(__file__).resolve().parent.parent / "interfaz"
tiempoMaximo = 120  # segundos por ejecución del script


def test_paginaInicio():
    app = AppTest.from_file(str(carpetaInterfaz / "app.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert "Plataforma" in app.title[0].value


def test_paginaHidraulicaSinCalcular():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "1_Hidraulica.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert "hidraulica_resultadosAnalisis" not in app.session_state


def test_paginaHidraulicaCalcula():
    """Caso IDEAM de referencia (Kaplan, H = 10 m, ηg = 0,85 y ηG = 0,95) calculado desde la interfaz."""
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "1_Hidraulica.py"), default_timeout=tiempoMaximo).run()
    app.sidebar.radio[1].set_value("Turbina y generador por separado").run()
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert not app.error

    estado = app.session_state["hidraulica_resultadosAnalisis"]
    maximo = estado["resultados"]["maximo"]
    assert maximo["CaudalEquipamiento"] == pytest.approx(3.4717000000000002, rel=1e-9)
    assert maximo["EnergiaAnual_kWh"] == pytest.approx(1032428.0985059995, rel=1e-9)
    # Las pestañas del canal y de la tubería usan el Qe calculado
    etiquetas = [metrica.label for metrica in app.metric]
    assert "Diámetro económico D (m)" in etiquetas
    assert "Número de Froude" in etiquetas


def test_paginaMareomotrizCalculaConValoresPorDefecto():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "2_Mareomotriz.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert not app.error
    resultados = app.session_state["mareomotriz_resultados"]
    assert resultados["lcoeBase_porKWh"] == pytest.approx(0.07394756153502048, rel=1e-9)
    assert resultados["energiaUtil_kWh"] == pytest.approx(22911539.80645161, rel=1e-9)
    etiquetas = [metrica.label for metrica in app.metric]
    assert "LCOE base (EUR/kWh)" in etiquetas


def test_paginaMareomotrizCambiaEntradas():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "2_Mareomotriz.py"), default_timeout=tiempoMaximo).run()
    app.selectbox(key="mareomotriz_direccion").set_value("Unidireccional").run()
    app.number_input(key="mareomotriz_numeroTurbinas").set_value(3).run()
    app.selectbox(key="mareomotriz_unidadEnergia").set_value("GWh").run()
    app.selectbox(key="mareomotriz_parametroSensibilidad").set_value("capex").run()
    assert not app.exception
    resultados = app.session_state["mareomotriz_resultados"]
    assert resultados["energiaUtil_kWh"] == pytest.approx(3 * 22911539.80645161 / 2, rel=1e-9)
    assert resultados["lcoeBase_porKWh"] == pytest.approx(2 * 0.07394756153502048, rel=1e-9)


def test_paginaSolarTermicaCalculaConValoresPorDefecto():
    """TMY de Ciudad de México, inclinación óptima (19°) y Klein: 22,91 m² y 12 colectores."""
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "3_SolarTermica.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert not app.error
    estado = app.session_state["solarTermica_resultados"]
    assert estado["inclinacion"] == 19
    dimensionamiento = estado["resultados"]["dimensionamiento"]
    assert dimensionamiento["numeroColectores"] == 12
    assert dimensionamiento["area_m2"] == pytest.approx(22.91, abs=0.01)
    assert "Colectores" in [metrica.label for metrica in app.metric]


def test_paginaSolarTermicaCorrelacionInformeEInclinacionManual():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "3_SolarTermica.py"), default_timeout=tiempoMaximo).run()
    app.selectbox(key="solarTermica_correlacion").set_value("informe").run()
    app.radio(key="solarTermica_modoInclinacion").set_value("Manual").run()
    app.slider(key="solarTermica_inclinacion").set_value(43).run()
    assert not app.exception
    estado = app.session_state["solarTermica_resultados"]
    assert estado["inclinacion"] == 43
    assert estado["sistema"].correlacion == "informe"


def test_paginaFotovoltaicaReproduceElExcel():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "4_Fotovoltaica.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert not app.error
    resultados = app.session_state["fotovoltaica_resultados"]["resultados"]
    assert resultados["energiaAnual_kWh"] == pytest.approx(7280.46373, rel=1e-9)
    assert resultados["factorPlanta"] == pytest.approx(0.16622063310502283, rel=1e-9)


def test_paginaFotovoltaicaConTmyYMWh():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "4_Fotovoltaica.py"), default_timeout=tiempoMaximo).run()
    app.radio(key="fotovoltaica_fuente").set_value("tmy").run()
    app.selectbox(key="fotovoltaica_unidadEnergia").set_value("MWh").run()
    assert not app.exception
    resultados = app.session_state["fotovoltaica_resultados"]["resultados"]
    assert resultados["radiacionAnual_kWhm2"] == pytest.approx(2287.663821134124, rel=1e-9)
    assert resultados["unidadEnergia"] == "MWh"


def test_paginaFotovoltaicaEntradaManual():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "4_Fotovoltaica.py"), default_timeout=tiempoMaximo).run()
    app.radio(key="fotovoltaica_fuente").set_value("manual").run()
    assert not app.exception
    resultados = app.session_state["fotovoltaica_resultados"]["resultados"]
    assert resultados["energiaAnual_kWh"] == pytest.approx(7280.46373, rel=1e-9)


def porEtiqueta(widgets, etiqueta):
    """Widget por su etiqueta (las claves de algunos widgets llevan la sugerencia vigente)."""
    return next(widget for widget in widgets if widget.label == etiqueta)


def test_paginaHidraulicaTurbinaManual():
    """Pestaña 4 en modo manual (caso Pelton_V2 con n = 500 rpm): ns ≈ 43,5 y Pelton de 2 inyectores."""
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "1_Hidraulica.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    app.number_input(key="hidraulica_velocidadGiro").set_value(500.0).run()
    assert not app.exception
    metricas = {m.label: m.value for m in app.metric}
    assert metricas["Velocidad específica ns"] == "43.5"
    assert porEtiqueta(app.selectbox, "Turbina a diseñar").value == "Pelton"
    assert porEtiqueta(app.number_input, "Número de chorros").value == 2
    assert "Diámetro del rodete Dm (m)" in metricas


@pytest.mark.parametrize("familia", ["Kaplan", "Francis", "Ossberger (Michell-Banki)"])
def test_paginaHidraulicaTurbinaOtrosTipos(familia):
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "1_Hidraulica.py"), default_timeout=tiempoMaximo).run()
    porEtiqueta(app.selectbox, "Turbina a diseñar").set_value(familia).run()
    assert not app.exception


def test_paginaHidraulicaTurbinaDesdeElModulo1():
    """Módulo 1 (IDEAM) → altura neta de la tubería → selección de turbina, sin excepciones."""
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "1_Hidraulica.py"), default_timeout=tiempoMaximo).run()
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert porEtiqueta(app.radio, "Caudal y altura").value == "Del módulo 1 y la tubería"
    etiquetas = [m.label for m in app.metric]
    assert "Altura neta Hn (m)" in etiquetas
    assert "Velocidad específica ns" in etiquetas


def test_paginaEolicaCalculaConValoresPorDefecto():
    """Providencia (NASA POWER a 50 m) con la GW 82/1500 a 100 m: factor de extrapolación 1,11154."""
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "5_Eolica.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert not app.error
    resultados = app.session_state["eolica_resultados"]["resultados"]
    assert resultados["factorExtrapolacion"] == pytest.approx(1.11154, rel=1e-4)
    assert resultados["filtro"]["eliminados"] == 70
    assert set(resultados["parques"]) == {"paralelas", "tresbolillo"}
    assert "Factor de planta" in [metrica.label for metrica in app.metric]


def test_paginaEolicaConBetzAdvierte():
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "5_Eolica.py"), default_timeout=tiempoMaximo).run()
    app.checkbox(key="eolica_betz").check().run()
    assert not app.exception
    assert any("Betz" in aviso.value for aviso in app.warning)


def test_paginaCorrientesCozumel():
    """Valores por defecto: piloto de Cozumel (E = 9,526 MWh/año)."""
    pytest.importorskip("xarray")
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "6_CorrientesMarinas.py"), default_timeout=tiempoMaximo).run()
    assert not app.exception
    assert not app.error
    resultados = app.session_state["corrientes_resultados"]["resultados"]
    assert resultados["energia"]["energia_Wh"] / 1e6 == pytest.approx(9.5263, rel=5e-3)
    assert resultados["direccionMediaHacia"] == pytest.approx(41.9, abs=0.05)


def test_paginaCorrientesLongitudEquivocada():
    """Con la longitud positiva el punto queda fuera del archivo: error claro, sin excepción."""
    pytest.importorskip("xarray")
    app = AppTest.from_file(str(carpetaInterfaz / "pages" / "6_CorrientesMarinas.py"), default_timeout=tiempoMaximo).run()
    app.number_input(key="corrientes_longitud").set_value(86.929).run()
    assert not app.exception
    assert app.error and "fuera del archivo" in app.error[0].value
