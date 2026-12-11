"""Pruebas de energias.mar.corrientes: Cozumel (sección 11.1) y validaciones del lector (11.3)."""
from datetime import date
from pathlib import Path

import numpy as np
import pytest

xr = pytest.importorskip("xarray")

from energias.mar.corrientes import AnalisisCorrientes, LectorCopernicus  # noqa: E402

rutaCozumel = Path(__file__).resolve().parent.parent / "data" / "mar" / "cozumelGlorys12v1Diario1993a2025.nc"


@pytest.fixture(scope="module")
def cozumel():
    metadatos, serie = LectorCopernicus(rutaCozumel).leer(20.5553, -86.9290, 13.5)
    return metadatos, serie, AnalisisCorrientes(serie, AnalisisCorrientes.turbinaCozumel()).calcular()


def test_cozumelLectura(cozumel):
    metadatos, serie, _ = cozumel
    assert metadatos["celda"] == pytest.approx((20.5, -87.0), abs=1e-4)
    assert metadatos["profundidadNivel"] == pytest.approx(13.467, abs=1e-3)
    assert metadatos["distanciaCelda_grados"] == pytest.approx(0.090, abs=1e-3)
    assert metadatos["producto"] == "cmems_mod_glo_phy_my_0.083deg_P1D-m"
    assert metadatos["advertencias"] == []
    assert serie.height == 12053


def test_cozumelResultados(cozumel):
    _, _, r = cozumel
    e = r["estadisticos"]
    esperado = {
        "velocidadMedia": 0.97291, "desviacionEstandar": 0.19976, "densidadPotenciaTeorica": 471.32, "densidadPotenciaReal": 528.40,
        "factorEnergia": 1.12111, "velocidadCubica": 1.01070, "densidadPotenciaWeibull": 528.43, "densidadPotenciaRayleigh": 900.15,
    }
    for clave, valor in esperado.items():
        assert e[clave] == pytest.approx(valor, rel=1e-3), clave
    assert r["weibull"]["forma"] == pytest.approx(5.6942, rel=1e-3)
    assert r["weibull"]["escala"] == pytest.approx(1.05178, rel=1e-3)
    assert r["weibull"]["escalaMaximaVerosimilitud"] == pytest.approx(1.05028, rel=1e-3)
    assert r["discretizacion"]["ancho"] == pytest.approx(0.048645, rel=1e-3)
    assert r["energia"]["potenciaNominal_W"] / 1000 == pytest.approx(4.2734, rel=1e-3)
    assert r["energia"]["energia_Wh"] / 1e6 == pytest.approx(9.5263, rel=5e-3)
    assert r["energiaSerie_Wh"] / 1e6 == pytest.approx(9.5598, rel=1e-3)
    assert abs(r["diferenciaValidacion"]) < 0.02
    assert r["energia"]["factorPlanta"] == pytest.approx(0.25448, rel=1e-3)
    assert r["direccionMediaHacia"] == pytest.approx(41.9, abs=0.05)
    assert r["rosa"]["Total_pct"].sum() == pytest.approx(100, abs=0.1)
    assert r["climatologia"].height == 12


def test_cozumelConBetz(cozumel):
    _, serie, _ = cozumel
    r = AnalisisCorrientes(serie, AnalisisCorrientes.turbinaCozumel(16 / 27)).calcular()
    assert r["energia"]["potenciaNominal_W"] / 1000 == pytest.approx(7.2354, rel=1e-3)
    assert r["energia"]["energia_Wh"] / 1e6 == pytest.approx(16.129, rel=5e-3)
    assert any("Betz" in a for a in r["advertencias"])


# ----------------------------------------------------------------------
# NetCDF sintéticos para las validaciones (sección 11.3)
# ----------------------------------------------------------------------
def netcdfSintetico(ruta, longitudes, latitudes=(20.5,), datasetId="cmems_mod_glo_phy_my_0.083deg_P1D-m_202311",
                    fechas=("2025-01-01", "2025-01-02", "2025-01-03"), tierraEn=None, fechaDescarga="2025-01-02T10:00:00Z"):
    tiempos = np.array(fechas, dtype="datetime64[ns]")
    forma = (len(tiempos), 2, len(latitudes), len(longitudes))
    uo, vo = np.full(forma, 0.6, dtype="float32"), np.full(forma, 0.8, dtype="float32")
    if tierraEn is not None:
        uo[:, :, :, tierraEn] = np.nan
        vo[:, :, :, tierraEn] = np.nan
    ds = xr.Dataset(
        {"uo": (("time", "depth", "latitude", "longitude"), uo), "vo": (("time", "depth", "latitude", "longitude"), vo)},
        coords={"time": tiempos, "depth": [5.0, 13.5], "latitude": list(latitudes), "longitude": list(longitudes)},
        attrs={"subset:datasetId": datasetId, "subset:date": fechaDescarga},
    )
    ds.to_netcdf(ruta)
    return ruta


def test_longitudConSignoEquivocado(tmp_path):
    """Archivo descargado con longitudes positivas (golfo de Bengala): error con ambos rangos."""
    ruta = netcdfSintetico(tmp_path / "bengala.nc", [86.917, 87.0])
    with pytest.raises(ValueError, match="longitud 86"):
        LectorCopernicus(ruta).leer(20.5553, -86.9290, 13.5)


def test_celdaLejanaAdvierte(tmp_path):
    """La celda más cercana es tierra; la siguiente con agua está a más de 1,5 celdas."""
    ruta = netcdfSintetico(tmp_path / "costa.nc", [-87.25, -87.1667, -87.0833, -87.0], tierraEn=[2, 3])
    metadatos, serie = LectorCopernicus(ruta).leer(20.5, -87.0, 13.5)
    assert metadatos["celda"][1] == pytest.approx(-87.1667, abs=1e-4)
    assert metadatos["advertencias"]
    assert serie["Velocidad_ms"].to_list() == pytest.approx([1.0] * 3, rel=1e-6)
    assert serie["Direccion_grados"][0] == pytest.approx(np.degrees(np.arctan2(0.6, 0.8)), rel=1e-6)


def test_noMezclarProductos(tmp_path):
    reanalisis = netcdfSintetico(tmp_path / "my.nc", [-87.0])
    pronostico = netcdfSintetico(tmp_path / "anfc.nc", [-87.0], datasetId="cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m_202406")
    with pytest.raises(ValueError, match="mezclan"):
        LectorCopernicus([reanalisis, pronostico]).leer(20.5, -87.0, 13.5)


def test_pronosticoSeDescarta(tmp_path):
    ruta = netcdfSintetico(tmp_path / "anfc.nc", [-87.0], datasetId="cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m_202406")
    metadatos, serie = LectorCopernicus(ruta).leer(20.5, -87.0, 13.5)
    assert serie.height == 2  # el 3 de enero es posterior a la fecha de descarga
    assert LectorCopernicus(ruta, fechaDescarga=date(2025, 1, 1)).leer(20.5, -87.0, 13.5)[1].height == 1


def test_concatenaSinDuplicados(tmp_path):
    a = netcdfSintetico(tmp_path / "a.nc", [-87.0], fechas=("2025-01-01", "2025-01-02"))
    b = netcdfSintetico(tmp_path / "b.nc", [-87.0], fechas=("2025-01-02", "2025-01-03"))
    assert LectorCopernicus([a, b]).leer(20.5, -87.0, 13.5)[1].height == 3


def test_validaciones(tmp_path):
    ruta = netcdfSintetico(tmp_path / "x.nc", [-87.0])
    with pytest.raises(ValueError):
        LectorCopernicus(ruta).leer(20.5, -87.0, 0)
    with pytest.raises(FileNotFoundError):
        LectorCopernicus(tmp_path / "noExiste.nc").leer(20.5, -87.0, 13.5)
