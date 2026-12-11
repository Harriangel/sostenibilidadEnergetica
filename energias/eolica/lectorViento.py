"""Lectura de series de viento: NASA POWER horario y estación (CSV), con preprocesamiento (sección 3.1).

Salida común: polars.DataFrame con FechaHora, Velocidad_ms, Direccion_grados y, si existen,
Presion_kPa y Temperatura_C, en resolución horaria.
"""
import io
import re
from pathlib import Path

import numpy as np
import polars as pl


def limpiarYPromediarHoras(df: pl.DataFrame) -> pl.DataFrame:
    """Ordena, quita duplicados y registros inválidos (v < 0 o nula) y, si la resolución es menor que
    1 h, promedia por hora: media aritmética de v, P y T y media vectorial de la dirección."""
    df = (
        df.filter(pl.col("Velocidad_ms").is_not_null() & pl.col("Velocidad_ms").is_not_nan() & (pl.col("Velocidad_ms") >= 0))
        .unique(subset=["FechaHora"], keep="first")
        .sort("FechaHora")
    )
    if df.height == 0:
        raise ValueError("La serie de viento no tiene registros válidos.")
    hora = pl.col("FechaHora").dt.truncate("1h")
    if df.select(hora.n_unique()).item() == df.height:
        return df.with_columns(hora.alias("FechaHora"))
    agregados = [pl.col("Velocidad_ms").mean()]
    if "Direccion_grados" in df.columns:
        radianes = pl.col("Direccion_grados").radians()
        agregados += [radianes.sin().mean().alias("_seno"), radianes.cos().mean().alias("_coseno")]
    for columna in ("Presion_kPa", "Temperatura_C"):
        if columna in df.columns:
            agregados.append(pl.col(columna).mean())
    horario = df.group_by(hora.alias("FechaHora")).agg(agregados).sort("FechaHora")
    if "Direccion_grados" in df.columns:
        horario = horario.with_columns(
            ((pl.arctan2(pl.col("_seno"), pl.col("_coseno")).degrees() + 360) % 360).alias("Direccion_grados")
        ).drop("_seno", "_coseno")
    return horario


class LectorNasaPower:
    """CSV horario de NASA POWER: encabezado entre -BEGIN HEADER- y -END HEADER-, luego YEAR,MO,DY,HR y
    las columnas WS<h>M y WD<h>M (h = altura de medición en m) y, opcionalmente, T2M (°C) y PS (kPa)."""

    valorFaltante = -999

    def __init__(self, rutaArchivo: Path):
        self.rutaArchivo = Path(rutaArchivo)

    def leer(self) -> tuple:
        """(metadatos, DataFrame horario). metadatos: latitud, longitud, alturaMedicion, encabezado."""
        if not self.rutaArchivo.exists():
            raise FileNotFoundError(f"No se encontró el archivo: {self.rutaArchivo}")
        lineas = self.rutaArchivo.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        try:
            fin = next(i for i, linea in enumerate(lineas) if linea.strip().startswith("-END HEADER-"))
        except StopIteration:
            raise ValueError("No se encontró el encabezado de NASA POWER (-END HEADER-).") from None
        encabezado = lineas[:fin + 1]
        ubicacion = next((l for l in encabezado if "Latitude" in l), "")
        coincidencia = re.search(r"Latitude\s+(-?[\d.]+)\s+Longitude\s+(-?[\d.]+)", ubicacion)
        df = pl.read_csv(io.StringIO("\n".join(lineas[fin + 1:])), infer_schema_length=0)
        columnaVelocidad = next((c for c in df.columns if re.fullmatch(r"WS\d+M", c)), None)
        columnaDireccion = next((c for c in df.columns if re.fullmatch(r"WD\d+M", c)), None)
        if columnaVelocidad is None or not {"YEAR", "MO", "DY", "HR"} <= set(df.columns):
            raise ValueError("El archivo de NASA POWER debe tener YEAR, MO, DY, HR y una columna de velocidad WS<h>M.")
        altura = float(re.findall(r"\d+", columnaVelocidad)[0])
        columnas = [
            pl.datetime(pl.col("YEAR").cast(pl.Int32), pl.col("MO").cast(pl.Int32), pl.col("DY").cast(pl.Int32), pl.col("HR").cast(pl.Int32)).alias("FechaHora"),
            pl.col(columnaVelocidad).cast(pl.Float64).alias("Velocidad_ms"),
        ]
        if columnaDireccion:
            columnas.append(pl.col(columnaDireccion).cast(pl.Float64).alias("Direccion_grados"))
        if "PS" in df.columns:
            columnas.append(pl.col("PS").cast(pl.Float64).alias("Presion_kPa"))
        if "T2M" in df.columns:
            columnas.append(pl.col("T2M").cast(pl.Float64).alias("Temperatura_C"))
        datos = df.select(columnas)
        faltante = pl.any_horizontal([pl.col(c) == self.valorFaltante for c in datos.columns if c != "FechaHora"])
        faltantes = datos.filter(faltante).height
        datos = datos.filter(~faltante)
        metadatos = {
            "latitud": float(coincidencia.group(1)) if coincidencia else None,
            "longitud": float(coincidencia.group(2)) if coincidencia else None,
            "alturaMedicion": altura,
            "registrosFaltantes": faltantes,
            "fuente": "NASA POWER",
        }
        return metadatos, limpiarYPromediarHoras(datos)


class LectorEstacion:
    """CSV de una estación: fecha-hora, velocidad (m/s), dirección (°) y, opcionales, presión (kPa) y temperatura (°C).

    Los nombres de las columnas son parámetros. Acepta resolución horaria o menor (10 min → promedios horarios).
    """

    def __init__(self, rutaArchivo: Path, columnaFecha: str = "FechaHora", columnaVelocidad: str = "Velocidad",
                 columnaDireccion: str = "Direccion", columnaPresion: str = "Presion", columnaTemperatura: str = "Temperatura",
                 formatoFecha: str = None):
        self.rutaArchivo = Path(rutaArchivo)
        self.columnas = {"FechaHora": columnaFecha, "Velocidad_ms": columnaVelocidad, "Direccion_grados": columnaDireccion,
                         "Presion_kPa": columnaPresion, "Temperatura_C": columnaTemperatura}
        self.formatoFecha = formatoFecha

    def leer(self) -> tuple:
        if not self.rutaArchivo.exists():
            raise FileNotFoundError(f"No se encontró el archivo: {self.rutaArchivo}")
        df = pl.read_csv(self.rutaArchivo, infer_schema_length=0, encoding="utf8-lossy")
        faltantes = [self.columnas[c] for c in ("FechaHora", "Velocidad_ms") if self.columnas[c] not in df.columns]
        if faltantes:
            raise ValueError(f"Faltan columnas en el archivo de la estación: {', '.join(faltantes)}.")
        fecha = pl.col(self.columnas["FechaHora"]).str.to_datetime(format=self.formatoFecha, strict=False)
        seleccion = [fecha.alias("FechaHora")]
        for interno, externo in self.columnas.items():
            if interno != "FechaHora" and externo in df.columns:
                seleccion.append(pl.col(externo).cast(pl.Float64, strict=False).alias(interno))
        datos = df.select(seleccion).filter(pl.col("FechaHora").is_not_null())
        return {"fuente": "estación", "alturaMedicion": None}, limpiarYPromediarHoras(datos)

    @staticmethod
    def desdeArreglos(fechas, velocidad, direccion=None, presion=None, temperatura=None) -> pl.DataFrame:
        """Serie a partir de arreglos (útil para pruebas y datos ya cargados)."""
        datos = {"FechaHora": list(fechas), "Velocidad_ms": np.asarray(velocidad, dtype=float)}
        for nombre, valores in (("Direccion_grados", direccion), ("Presion_kPa", presion), ("Temperatura_C", temperatura)):
            if valores is not None:
                datos[nombre] = np.asarray(valores, dtype=float)
        return limpiarYPromediarHoras(pl.DataFrame(datos))
