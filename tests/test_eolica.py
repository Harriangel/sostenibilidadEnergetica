"""Pruebas del módulo eólico: estela, lectores y análisis (secciones 3.1, 7 y 11.2 de la metodología)."""
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from energias.comun.recursoCinetico import LIMITE_BETZ, TurbinaCinetica
from energias.eolica.analisisEolico import AnalisisEolico
from energias.eolica.estela import DisposicionParque, ModeloJensen, ParqueEolico
from energias.eolica.lectorViento import LectorEstacion, LectorNasaPower

rutaProvidencia = Path(__file__).resolve().parent.parent / "data" / "eolica" / "providenciaNasaPower2025.csv"
velocidad = [6.87, 7.746667, 10.661667, 5.983333, 6.673333, 7.95, 9.071667, 6.061667, 8.951667,
             11.448333, 6.258333, 7.246667, 8.153333, 9.486667, 7.0, 8.87, 10.283333, 4.43]
presion = [100.57, 99.243333, 99.813333, 99.931667, 99.866667, 100.618333, 99.846667, 100.438333, 100.446667,
           99.913333, 100.313333, 100.641667, 100.561667, 100.718333, 100.046667, 99.3, 99.76, 99.23]
temperatura = [18.88, 29.128333, 23.471667, 27.161667, 27.658333, 26.291667, 23.183333, 24.838333, 25.093333,
               26.153333, 26.948333, 29.151667, 21.921667, 25.808333, 27.458333, 28.798333, 28.455, 28.96]


def serieEscuintla():
    fechas = [datetime(2025, 11, 13) + timedelta(hours=i) for i in range(18)]
    return LectorEstacion.desdeArreglos(fechas, velocidad, presion=presion, temperatura=temperatura)


def analisisEscuintla(cp):
    turbina = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22, coeficientePotencia=cp)
    analisis = AnalisisEolico(serieEscuintla(), 100, turbina, 100, 0.1)
    return analisis.calcular(analisis.disposicionesEstandar())


@pytest.fixture(scope="module")
def escuintlaBetz():
    return analisisEscuintla(LIMITE_BETZ)


# ----------------------------------------------------------------------
# Estela
# ----------------------------------------------------------------------
def test_modeloJensen():
    modelo = ModeloJensen(82.3, 100, 0.1, 0.88)
    assert modelo.constanteDecaimiento == pytest.approx(0.072382, rel=1e-3)
    assert float(modelo.deficit(5 * 82.3)) == pytest.approx(0.21995, rel=1e-3)
    assert float(modelo.deficit(10 * 82.3)) == pytest.approx(0.10910, rel=1e-3)
    assert float(modelo.diametroEstela(5 * 82.3)) / 82.3 == pytest.approx(1.72382, rel=1e-3)


def test_fraccionArea():
    assert ModeloJensen.fraccionArea(2.0, 1.0, 3.0) == 0
    assert ModeloJensen.fraccionArea(2.0, 1.0, 0.5) == 1
    assert ModeloJensen.fraccionArea(1.0, 1.0, 0.0) == pytest.approx(1.0)
    media = ModeloJensen.fraccionArea(100.0, 1.0, 100.0)  # borde de una estela muy grande: casi la mitad del rotor
    assert media == pytest.approx(0.5, abs=0.01)


def test_disposiciones():
    paralelas = DisposicionParque.generar("paralelas", 2, 2, 500, 300)
    tresbolillo = DisposicionParque.generar("tresbolillo", 2, 2, 500, 300)
    assert paralelas.tolist() == [[0, 0], [0, 300], [500, 0], [500, 300]]
    assert tresbolillo.tolist() == [[0, 0], [0, 300], [500, 150], [500, 450]]
    assert DisposicionParque.advertenciasSeparacion(4 * 82.3, 2 * 82.3, 82.3) and not DisposicionParque.advertenciasSeparacion(5 * 82.3, 3 * 82.3, 82.3)
    with pytest.raises(ValueError):
        DisposicionParque.generar("circular", 2, 2, 500, 300)


def test_desdeGeograficas():
    """Viento desde el este (90°): va hacia el oeste; una turbina 100 m al oeste queda 100 m a favor del viento."""
    xy = DisposicionParque.desdeGeograficas([[0, 0], [-100, 0]], 90)
    assert xy[1, 0] == pytest.approx(100) and xy[1, 1] == pytest.approx(0, abs=1e-9)


def test_tresbolilloA10DQuedaEnLaEstela():
    """En tresbolillo, la fila a 10D (alineada con la primera) queda dentro de la estela."""
    D = 82.3
    modelo = ModeloJensen(D, 100, 0.1)
    deficits = modelo.deficits(DisposicionParque.generar("tresbolillo", 3, 1, 5 * D, 3 * D))
    assert deficits[1] == 0
    assert deficits[2] == pytest.approx(0.10910, rel=1e-3)


# ----------------------------------------------------------------------
# Escuintla (sección 11.2)
# ----------------------------------------------------------------------
def test_escuintlaEstadisticos(escuintlaBetz):
    e = escuintlaBetz["estadisticos"]
    esperado = {"velocidadMedia": 7.95259, "densidad": 1.16506, "densidadPotenciaTeorica": 292.98, "densidadPotenciaReal": 338.00,
                "factorEnergia": 1.15366, "velocidadCubica": 8.3407, "intensidadTurbulencia": 0.23119,
                "densidadPotenciaWeibull": 339.80, "densidadPotenciaRayleigh": 559.56}
    for clave, valor in esperado.items():
        assert e[clave] == pytest.approx(valor, rel=1e-3), clave
    assert escuintlaBetz["weibull"]["forma"] == pytest.approx(4.9077, rel=1e-3)
    assert escuintlaBetz["weibull"]["escala"] == pytest.approx(8.67071, rel=1e-3)
    assert escuintlaBetz["discretizacion"]["ancho"] == pytest.approx(0.39763, rel=1e-3)
    assert escuintlaBetz["filtro"]["eliminados"] == 0
    assert escuintlaBetz["factorExtrapolacion"] == 1.0


@pytest.mark.parametrize(
    "cp, e1, paralelas, fpParalelas, perdidas, tresbolillo, fpTresbolillo",
    [(LIMITE_BETZ, 8274.6, 25426.3, 0.48376, 0.23180, 33098.4, 0.62973),
     (0.45, 6800.1, 20357.5, 0.38732, 0.25158, 27200.5, 0.51751)],
)
def test_escuintlaParque(cp, e1, paralelas, fpParalelas, perdidas, tresbolillo, fpTresbolillo):
    """Tolerancia de 0,5 % (sección 11.2)."""
    r = analisisEscuintla(cp)
    assert r["energia"]["energia_Wh"] / 1e6 == pytest.approx(e1, rel=5e-3)
    filas, escalonado = r["parques"]["paralelas"], r["parques"]["tresbolillo"]
    assert np.round(filas["deficits"], 4).tolist() == [0, 0, 0.2199, 0.2199]
    assert filas["energiaParque_Wh"] / 1e6 == pytest.approx(paralelas, rel=5e-3)
    assert filas["factorPlanta"] == pytest.approx(fpParalelas, rel=5e-3)
    assert filas["perdidasEstela"] == pytest.approx(perdidas, rel=5e-3)
    assert escalonado["deficits"].tolist() == [0, 0, 0, 0]
    assert escalonado["energiaParque_Wh"] / 1e6 == pytest.approx(tresbolillo, rel=5e-3)
    assert escalonado["factorPlanta"] == pytest.approx(fpTresbolillo, rel=5e-3)


def test_escuintlaAdvertencias(escuintlaBetz):
    """Validación cruzada +2,28 % (corrección G), Cp de Betz y periodo menor de un año."""
    assert escuintlaBetz["diferenciaValidacion"] == pytest.approx(0.0228, abs=5e-4)
    textos = " ".join(escuintlaBetz["advertencias"])
    assert "difiere" in textos and "Betz" in textos and "un año" in textos


def test_extrapolacion():
    turbina = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22)
    analisis = AnalisisEolico(serieEscuintla(), 50, turbina, 100, 0.1)
    assert analisis.factorExtrapolacion() == pytest.approx(1.11154, rel=1e-4)
    r = analisis.calcular()
    assert r["estadisticos"]["velocidadMedia"] == pytest.approx(7.95259 * 1.11154, rel=1e-4)


# ----------------------------------------------------------------------
# Lectores
# ----------------------------------------------------------------------
def test_promediosHorariosConMediaVectorial():
    """Datos de 10 minutos: la dirección horaria de 350° y 10° es 0°, no 180°."""
    fechas = [datetime(2025, 1, 1, 0, 0), datetime(2025, 1, 1, 0, 10), datetime(2025, 1, 1, 1, 0), datetime(2025, 1, 1, 1, 10)]
    serie = LectorEstacion.desdeArreglos(fechas, [4, 6, 8, 10], direccion=[350, 10, 80, 100])
    assert serie.height == 2
    assert serie["Velocidad_ms"].to_list() == [5, 9]
    assert min(serie["Direccion_grados"][0], 360 - serie["Direccion_grados"][0]) == pytest.approx(0, abs=1e-9)
    assert serie["Direccion_grados"][1] == pytest.approx(90)


def test_lectorEstacionCsv(tmp_path):
    ruta = tmp_path / "estacion.csv"
    ruta.write_text("FechaHora,Velocidad,Direccion\n2025-01-01 00:00,5,90\n2025-01-01 01:00,-1,90\n2025-01-01 02:00,7,100\n", encoding="utf-8")
    _, serie = LectorEstacion(ruta).leer()
    assert serie["Velocidad_ms"].to_list() == [5, 7]  # el registro negativo se elimina
    with pytest.raises(ValueError):
        LectorEstacion(ruta, columnaVelocidad="Viento").leer()


def test_lectorNasaPowerProvidencia():
    metadatos, serie = LectorNasaPower(rutaProvidencia).leer()
    assert metadatos["alturaMedicion"] == 50 and metadatos["latitud"] == pytest.approx(13.3279)
    assert serie.height == 8760
    assert {"FechaHora", "Velocidad_ms", "Direccion_grados"} <= set(serie.columns)


def test_providencia():
    """Providencia a 50 m con la densidad fija del Excel (especificacionPlataforma.md, §4.3)."""
    _, serie = LectorNasaPower(rutaProvidencia).leer()
    turbina = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22)
    r = AnalisisEolico(serie, 50, turbina, 50, 0.1, presionFija_kPa=101.13, temperaturaFija_C=28).calcular()
    e = r["estadisticos"]
    assert r["filtro"]["eliminados"] == 70
    assert e["densidad"] == pytest.approx(1.169875, rel=1e-5)
    assert e["velocidadMedia"] == pytest.approx(7.96446, rel=1e-4)
    assert r["weibull"]["forma"] == pytest.approx(3.95485, rel=1e-3)
    assert r["weibull"]["escala"] == pytest.approx(8.79256, rel=1e-3)
    assert e["densidadPotenciaReal"] == pytest.approx(368.863, rel=1e-3)
    assert e["factorEnergia"] == pytest.approx(1.24820, rel=1e-3)
    assert r["direccionPredominante"]["direccion"] == 60
    assert r["direccionPredominante"]["porcentaje"] == pytest.approx(59.3, abs=0.05)
    assert r["rosa"]["Total_pct"].sum() == pytest.approx(100, abs=0.1)
    assert r["perfilHorario"].height == 24
    assert any("presión ni temperatura" in a for a in r["advertencias"])
    assert not any("un año" in a for a in r["advertencias"])  # 8.760 horas cubren el año completo


def test_validacionesAnalisis():
    turbina = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6)
    with pytest.raises(ValueError):
        AnalisisEolico(serieEscuintla(), 100, turbina, 0.05, 0.1)
