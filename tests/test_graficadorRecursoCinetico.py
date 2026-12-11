"""Pruebas de las gráficas del recurso cinético (sección 9.8 de la metodología)."""
from datetime import datetime, timedelta

import numpy as np
import polars as pl
import pytest

from energias.comun.graficadorRecursoCinetico import GraficadorRecursoCinetico, conComa
from energias.comun.recursoCinetico import (
    Discretizacion, DistribucionWeibull, RosaDirecciones, TurbinaCinetica, EnergiaAnual,
)
from energias.eolica.estela import DisposicionParque, ModeloJensen

graficador = GraficadorRecursoCinetico()
rng = np.random.default_rng(7)
weibull = DistribucionWeibull(2.0, 8.0)
velocidad = weibull.escala * rng.weibull(weibull.forma, 5000)


def test_formatoComa():
    assert conComa(0.5, 1) == "0,5"
    from energias.comun.graficadorRecursoCinetico import COMA
    assert COMA(0.5, 0) == "0,5"


def test_rosaSumaCien():
    rosa = RosaDirecciones(12, (3, 6, 9, 12))
    df = rosa.calcular(rng.uniform(0, 360, 3000), velocidad[:3000])
    fig = graficador.crearFiguraRosa(df, rosa, "viento")
    alturas = sum(p.get_height() for p in fig.axes[0].patches)
    assert alturas == pytest.approx(100, abs=0.1)


def test_histogramaIntegraUno():
    fig = graficador.crearFiguraHistograma(velocidad, weibull, 3, "viento")
    barras = fig.axes[0].patches
    assert sum(b.get_height() * b.get_width() for b in barras) == pytest.approx(1, abs=1e-3)


def test_energiaPorIntervaloSumaLaEnergia():
    turbina = TurbinaCinetica(82.3, 3, potenciaNominal=1.5e6, velocidadCorte=22)
    disc = Discretizacion.calcular(weibull, float(weibull.escala * 0.886227))
    energia = EnergiaAnual.calcular(turbina, 1.225, disc)["energia_Wh"] / 1e6
    potencias = turbina.potencia(disc["velocidades"], 1.225)
    df = GraficadorRecursoCinetico.energiaPorIntervalo(disc, potencias, 1.0, 0.5)
    assert df["Energia_MWh"].sum() == pytest.approx(energia, rel=1e-3)
    fig = graficador.crearFiguraEnergiaIntervalos(disc, potencias, 1.0, "viento", 3, 22)
    assert sum(p.get_height() for p in fig.axes[0].patches) == pytest.approx(energia, rel=1e-3)
    fig = graficador.crearFiguraHistograma(velocidad, weibull, 3, "viento", discretizacion=disc, potencias=potencias)
    assert len(fig.axes) == 2  # dos paneles, nunca dos ejes y
    assert sum(p.get_height() for p in fig.axes[1].patches) == pytest.approx(100, abs=0.1)


def test_disposicion():
    D = 82.3
    modelo = ModeloJensen(D, 100, 0.1)
    textos = {}
    for tipo in DisposicionParque.tipos:
        xy = DisposicionParque.generar(tipo, 2, 2, 5 * D, 3 * D)
        fig = graficador.crearFiguraDisposicion(xy, D, modelo.constanteDecaimiento, modelo.deficits(xy), 60)
        textos[tipo] = [t.get_text() for t in fig.axes[0].texts if t.get_text().startswith("δ")]
    assert textos["paralelas"] == ["δ = 0,22", "δ = 0,22"]
    assert textos["tresbolillo"] == []


def test_serieYClimatologia():
    fechas = [datetime(2020, 1, 1) + timedelta(days=i) for i in range(800)]
    v = 1 + 0.2 * np.sin(np.arange(800) / 58)
    assert graficador.crearFiguraSerie(fechas, v, "agua").axes
    corta = [datetime(2025, 1, 1) + timedelta(hours=i) for i in range(18)]
    assert graficador.crearFiguraSerie(corta, v[:18], "viento").axes
    clima = pl.DataFrame({"Mes": list(range(1, 13)), "Media_ms": [1.0] * 12, "P10_ms": [0.8] * 12, "P90_ms": [1.2] * 12})
    assert graficador.crearFiguraClimatologia(clima, 1.0).axes
    with pytest.raises(ValueError):
        graficador.crearFiguraSerie(fechas, v, "aire")


def test_exportacion300ppp(tmp_path):
    fig = graficador.crearFiguraHistograma(velocidad, weibull, 3, "viento")
    rutas = GraficadorRecursoCinetico(tmp_path).guardarFigura(fig, "histograma")
    assert all(r.exists() for r in rutas)
    assert GraficadorRecursoCinetico.figuraABytes(fig, "png")[:4] == b"\x89PNG"
    with pytest.raises(ValueError):
        graficador.guardarFigura(fig, "sinCarpeta")
