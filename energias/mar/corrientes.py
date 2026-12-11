"""Corrientes marinas: lectura de Copernicus Marine (NetCDF) y energía anual de una turbina de corriente.

Implementa las secciones 3.2 y 4 a 6 de docs/especificaciones/vientoCorrientes/
Metodologia_caracterizacion_velocidad_viento_agua.md con las correcciones B, C, D e I de
especificacionPlataforma.md. xarray se importa al leer, para que el resto del paquete no lo necesite.
"""
import math
from datetime import date, datetime
from pathlib import Path

import numpy as np
import polars as pl

from energias.comun.recursoCinetico import (
    Discretizacion, DistribucionWeibull, EnergiaAnual, EstadisticaVelocidad, RosaDirecciones, TurbinaCinetica,
    direccionVectorMedio,
)


class LectorCopernicus:
    """NetCDF diario de Copernicus Marine (GLORYS12V1 o análisis-pronóstico) con uo y vo en m/s."""

    productos = {
        "cmems_mod_glo_phy_my_0.083deg_P1D-m": "GLORYS12V1, reanálisis multianual",
        "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m": "Análisis y pronóstico",
    }
    margenCeldas = 1.5
    kmPorGrado = 111.32

    def __init__(self, rutasArchivos, fechaDescarga: date = None):
        """rutasArchivos: una ruta o una lista de archivos del MISMO producto (se concatenan por tiempo).
        fechaDescarga: para el producto de análisis-pronóstico, se descartan las fechas posteriores (por
        defecto, la del atributo subset:date o hoy)."""
        self.rutas = [Path(r) for r in (rutasArchivos if isinstance(rutasArchivos, (list, tuple)) else [rutasArchivos])]
        if not self.rutas:
            raise ValueError("Indica al menos un archivo NetCDF.")
        self.fechaDescarga = fechaDescarga

    @classmethod
    def identificarProducto(cls, atributos: dict, nombreArchivo: str) -> str:
        """Por el atributo subset:datasetId (corrección I) o, si falta, por el nombre del archivo."""
        texto = str(atributos.get("subset:datasetId", "")) or nombreArchivo
        for identificador in cls.productos:
            if identificador in texto or identificador in nombreArchivo:
                return identificador
        return "desconocido"

    def abrir(self):
        import xarray as xr

        conjuntos, producto, fechasDescarga = [], None, []
        for ruta in self.rutas:
            if not ruta.exists():
                raise FileNotFoundError(f"No se encontró el archivo: {ruta}")
            ds = xr.load_dataset(ruta)  # carga en memoria y cierra el archivo (en Windows no queda bloqueado)
            faltantes = [v for v in ("uo", "vo") if v not in ds.data_vars]
            if faltantes or not {"time", "latitude", "longitude"} <= set(ds.dims):
                raise ValueError(f"{ruta.name} no tiene las variables uo y vo con dimensiones time, latitude y longitude.")
            identificador = self.identificarProducto(ds.attrs, ruta.name)
            if producto is not None and identificador != producto:
                raise ValueError(
                    "No se mezclan productos de Copernicus (reanálisis y análisis-pronóstico): analízalos por separado."
                )
            producto = identificador
            if "subset:date" in ds.attrs:
                fechasDescarga.append(str(ds.attrs["subset:date"])[:10])
            conjuntos.append(ds)
        ds = conjuntos[0] if len(conjuntos) == 1 else xr.concat(conjuntos, dim="time")
        ds = ds.sortby("time")
        _, unicos = np.unique(ds["time"].values, return_index=True)
        ds = ds.isel(time=np.sort(unicos))
        if producto == "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m":
            limite = self.fechaDescarga or (date.fromisoformat(min(fechasDescarga)) if fechasDescarga else date.today())
            ds = ds.sel(time=ds["time"] <= np.datetime64(limite))
        return ds, producto

    @classmethod
    def tamanoCelda(cls, ds) -> float:
        """Separación de la malla en grados (1/12° si el archivo tiene un solo punto)."""
        separaciones = [np.median(np.diff(ds[eje].values)) for eje in ("latitude", "longitude") if ds.sizes[eje] > 1]
        return float(abs(separaciones[0])) if separaciones else 1 / 12

    @classmethod
    def validarPunto(cls, ds, latitud: float, longitud: float) -> None:
        """El punto debe estar dentro del rango del archivo ampliado en 1,5 celdas (corrección B)."""
        margen = cls.margenCeldas * cls.tamanoCelda(ds)
        latitudes, longitudes = ds["latitude"].values, ds["longitude"].values
        dentro = (latitudes.min() - margen <= latitud <= latitudes.max() + margen
                  and longitudes.min() - margen <= longitud <= longitudes.max() + margen)
        if not dentro:
            raise ValueError(
                f"El punto ({latitud}, {longitud}) está fuera del archivo: latitud {latitudes.min():.4f} a {latitudes.max():.4f}, "
                f"longitud {longitudes.min():.4f} a {longitudes.max():.4f} (margen de {margen:.3f}°). "
                "¿Se descargó con longitudes positivas (este) en lugar de negativas (oeste)?"
            )

    def leer(self, latitud: float, longitud: float, profundidadEje: float) -> tuple:
        """(metadatos, DataFrame diario con Fecha, uo_ms, vo_ms, Velocidad_ms y Direccion_grados hacia la que fluye)."""
        if not -90 <= latitud <= 90 or not -180 <= longitud <= 360:
            raise ValueError("Coordenadas fuera de rango (latitud en [−90, 90], longitud en grados decimales).")
        if profundidadEje <= 0:
            raise ValueError("La profundidad del eje debe ser positiva.")
        ds, producto = self.abrir()
        self.validarPunto(ds, latitud, longitud)
        nivel = ds.sel(depth=profundidadEje, method="nearest") if "depth" in ds.dims else ds
        profundidadReal = float(nivel["depth"]) if "depth" in nivel.coords else None

        tamano = self.tamanoCelda(ds)
        candidatas = []
        for la in ds["latitude"].values:
            for lo in ds["longitude"].values:
                distancia = math.hypot(float(la) - latitud, float(lo) - longitud)
                candidatas.append((distancia, float(la), float(lo)))
        celda = None
        for distancia, la, lo in sorted(candidatas):
            uo = nivel["uo"].sel(latitude=la, longitude=lo).values.ravel().astype(float)
            if not np.isnan(uo).any():
                vo = nivel["vo"].sel(latitude=la, longitude=lo).values.ravel().astype(float)
                if not np.isnan(vo).any():
                    celda = (distancia, la, lo, uo, vo)
                    break
        if celda is None:
            raise ValueError("Ninguna celda del archivo tiene agua en todos los tiempos al nivel elegido.")
        distancia, la, lo, uo, vo = celda
        advertencias = []
        if distancia > self.margenCeldas * tamano:
            advertencias.append(
                f"La celda usada está a {distancia:.3f}° del punto (más de 1,5 celdas): el punto puede estar en la sombra de la costa."
            )
        fechas = [datetime.fromisoformat(str(t)[:19]) for t in np.datetime_as_string(ds["time"].values, unit="s")]
        serie = pl.DataFrame({"Fecha": fechas, "uo_ms": uo, "vo_ms": vo}).with_columns(
            (pl.col("uo_ms") ** 2 + pl.col("vo_ms") ** 2).sqrt().alias("Velocidad_ms"),
            ((pl.arctan2(pl.col("uo_ms"), pl.col("vo_ms")).degrees() + 360) % 360).alias("Direccion_grados"),
        )
        metadatos = {
            "producto": producto,
            "descripcionProducto": self.productos.get(producto, "Producto no identificado"),
            "celda": (la, lo),
            "distanciaCelda_grados": distancia,
            "distanciaCelda_km": math.hypot((la - latitud) * self.kmPorGrado, (lo - longitud) * self.kmPorGrado * math.cos(math.radians(latitud))),
            "profundidadNivel": profundidadReal,
            "tamanoCelda_grados": tamano,
            "advertencias": advertencias,
        }
        return metadatos, serie


class AnalisisCorrientes:
    """Recurso de corrientes de un punto y energía anual de una turbina de corriente."""

    densidadPorDefecto = 1023.6  # kg/m³ (Alcérreca-Huerta et al., 2019)
    clasesRosa = (0.4, 0.6, 0.8, 1.0)
    toleranciaValidacionCruzada = 0.02
    limitaciones = (
        "La malla de ~9 km no resuelve chorros estrechos junto a la costa (en Cozumel, de 200 a 250 m de ancho).",
        "Los promedios diarios suavizan la variación dentro del día: el factor de energía resulta algo menor que con datos horarios.",
    )

    def __init__(self, serie: pl.DataFrame, turbina: TurbinaCinetica, densidad: float = densidadPorDefecto,
                 filtroIqr: bool = False, fraccionIntervalo: float = 0.05):
        if not {"Velocidad_ms", "Fecha"} <= set(serie.columns) or serie.height < 2:
            raise ValueError("La serie debe tener Fecha y Velocidad_ms y al menos dos registros.")
        if densidad <= 0:
            raise ValueError("La densidad del agua debe ser positiva.")
        self.serieOriginal = serie
        self.turbina = turbina
        self.densidad = densidad
        self.filtroIqr = filtroIqr
        self.fraccionIntervalo = fraccionIntervalo

    @staticmethod
    def climatologiaMensual(serie: pl.DataFrame) -> pl.DataFrame:
        """Media y percentiles 10 y 90 de la velocidad por mes del año."""
        return (
            serie.group_by(pl.col("Fecha").dt.month().alias("Mes"))
            .agg(
                pl.col("Velocidad_ms").mean().alias("Media_ms"),
                pl.col("Velocidad_ms").quantile(0.1, interpolation="linear").alias("P10_ms"),
                pl.col("Velocidad_ms").quantile(0.9, interpolation="linear").alias("P90_ms"),
            )
            .sort("Mes")
        )

    def calcular(self) -> dict:
        serie = self.serieOriginal
        filtro = EstadisticaVelocidad.filtroIqr(serie["Velocidad_ms"].to_numpy())
        if self.filtroIqr:
            serie = serie.filter(pl.Series(filtro["conservar"]))
        velocidad = serie["Velocidad_ms"].to_numpy()
        estadisticos = EstadisticaVelocidad.calcular(velocidad, self.densidad)
        ajuste = DistribucionWeibull.ajustar(velocidad, estadisticos["velocidadMedia"])
        weibull = ajuste["distribucion"]
        discretizacion = Discretizacion.calcular(weibull, estadisticos["velocidadMedia"], self.fraccionIntervalo)
        energia = EnergiaAnual.calcular(self.turbina, self.densidad, discretizacion)
        energiaSerie = EnergiaAnual.energiaSerie(self.turbina, self.densidad, velocidad)
        diferencia = energia["energia_Wh"] / energiaSerie - 1 if energiaSerie > 0 else float("nan")

        advertencias = []
        if self.turbina.usaLimiteBetz:
            advertencias.append("Cp = 16/27 (límite de Betz): la energía es un máximo teórico; los rotores reales tienen Cp de 0,35 a 0,50.")
        if abs(diferencia) > self.toleranciaValidacionCruzada:
            advertencias.append(f"La energía con la Weibull difiere {diferencia:+.2%} de la calculada con la serie.")

        resultados = {
            "serie": serie,
            "filtro": filtro,
            "estadisticos": estadisticos | {"densidadPotenciaWeibull": weibull.densidadPotencia(self.densidad)},
            "weibull": {k: v for k, v in ajuste.items() if k != "distribucion"},
            "distribucion": weibull,
            "discretizacion": discretizacion,
            "energia": energia,
            "energiaSerie_Wh": energiaSerie,
            "diferenciaValidacion": diferencia,
            "climatologia": self.climatologiaMensual(serie),
            "advertencias": advertencias,
            "limitaciones": list(self.limitaciones),
        }
        if {"uo_ms", "vo_ms"} <= set(serie.columns):
            resultados["direccionMediaHacia"] = direccionVectorMedio(serie["uo_ms"].to_numpy(), serie["vo_ms"].to_numpy())
        if "Direccion_grados" in serie.columns:
            rosa = RosaDirecciones(16, self.clasesRosa)
            dfRosa = rosa.calcular(serie["Direccion_grados"].to_numpy(), velocidad)
            resultados["rosa"] = dfRosa
            resultados["clasesRosa"] = self.clasesRosa
            resultados["direccionPredominante"] = RosaDirecciones.predominante(dfRosa)
        return resultados

    @staticmethod
    def turbinaCozumel(coeficientePotencia: float = 0.35) -> TurbinaCinetica:
        """Turbina del piloto de Cozumel: D = 3 m, arranque 0,69 m/s, nominal 1,5 m/s, sin corte, disponibilidad 0,85."""
        return TurbinaCinetica(3.0, 0.69, velocidadNominal=1.5, coeficientePotencia=coeficientePotencia, disponibilidad=0.85)
