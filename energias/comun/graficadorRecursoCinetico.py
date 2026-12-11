"""Gráficas del recurso cinético (viento y corrientes) según la sección 9 de la metodología.

API Figure de matplotlib; coma decimal en los ejes; rejilla solo en y; sin bordes superior ni derecho;
nunca dos ejes y (las magnitudes distintas van en paneles apilados); exportación a 300 dpi.
"""
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
from matplotlib.figure import Figure

from energias.comun.graficos import Graficos
from energias.comun.recursoCinetico import DistribucionWeibull, RosaDirecciones, pdfRayleigh

AZUL, NARANJA, GRIS = "#257de0", "#f47230", "#666666"
AZUL_CLARO = "#C9DDF5"
ESCALA_ROSA = ("#cfe3fa", "#9cc5f2", "#5fa1e8", "#257de0", "#13489c")
COMA = Graficos.formatoComaDecimal()
MESES = ("E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D")


def conComa(valor: float, decimales: int = 2) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


class GraficadorRecursoCinetico:
    """Figuras de la sección 9 para el viento ('viento') y el agua de mar ('agua')."""

    resolucion = 300
    tamanos = {False: ((7.2, 3.2), 10), True: ((3.3, 2.3), 7)}  # compacta: (tamaño en pulgadas, fuente)
    fluidos = ("viento", "agua")

    def __init__(self, carpetaSalidas: Path = None):
        self.carpetaSalidas = Path(carpetaSalidas) if carpetaSalidas is not None else None

    # ------------------------------------------------------------------
    # Utilidades de estilo
    # ------------------------------------------------------------------
    def nuevaFigura(self, compacta: bool = False, filas: int = 1, altoExtra: float = 1.0, **opciones):
        (ancho, alto), fuente = self.tamanos[compacta]
        with matplotlib.rc_context({"font.size": fuente, "axes.titlesize": fuente + 1, "legend.fontsize": fuente - 1}):
            fig = Figure(figsize=(ancho, alto * altoExtra), layout="constrained")
            ejes = fig.subplots(filas, 1, **opciones) if filas > 1 else fig.subplots(**opciones)
        return fig, ejes

    @staticmethod
    def estilo(ax, formatoX: bool = True) -> None:
        ax.grid(True, axis="y", color="#dddddd", linewidth=0.8)
        ax.grid(False, axis="x")
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        ax.yaxis.set_major_formatter(COMA)
        if formatoX:
            ax.xaxis.set_major_formatter(COMA)
        leyenda = ax.get_legend()
        if leyenda is not None:
            leyenda.set_frame_on(False)

    @staticmethod
    def validarFluido(fluido: str) -> None:
        if fluido not in GraficadorRecursoCinetico.fluidos:
            raise ValueError("El fluido debe ser 'viento' o 'agua'.")

    # ------------------------------------------------------------------
    # 9.2 Serie histórica
    # ------------------------------------------------------------------
    def crearFiguraSerie(self, fechas, velocidad, fluido: str, compacta: bool = False) -> Figure:
        self.validarFluido(fluido)
        df = pl.DataFrame({"Fecha": list(fechas), "v": np.asarray(velocidad, dtype=float)}).sort("Fecha")
        dias = (df["Fecha"].max() - df["Fecha"].min()).total_seconds() / 86400
        fig, ax = self.nuevaFigura(compacta)
        if dias < 7:
            ax.plot(df["Fecha"].to_list(), df["v"].to_numpy(), color=AZUL, linewidth=1.2, label="Dato original")
        else:
            diario = df.group_by_dynamic("Fecha", every="1d").agg(pl.col("v").mean()).sort("Fecha")
            if dias <= 366:
                delgada, etiquetaDelgada = diario, "Promedio diario"
                gruesa = diario.with_columns(pl.col("v").rolling_mean(7, min_samples=1, center=True))
                etiquetaGruesa = "Media móvil de 7 días"
            else:
                delgada = df.group_by_dynamic("Fecha", every="1mo").agg(pl.col("v").mean()).sort("Fecha")
                etiquetaDelgada = "Promedio mensual"
                gruesa = diario.with_columns(pl.col("v").rolling_mean(365, min_samples=180, center=True))
                etiquetaGruesa = "Media móvil de 365 días"
            ax.plot(delgada["Fecha"].to_list(), delgada["v"].to_numpy(), color=AZUL, linewidth=0.8, alpha=0.45, label=etiquetaDelgada)
            ax.plot(gruesa["Fecha"].to_list(), gruesa["v"].to_numpy(), color=AZUL, linewidth=2, label=etiquetaGruesa)
        media = float(df["v"].mean())
        ax.axhline(media, color=GRIS, linestyle="--", linewidth=1, label=f"Media: {conComa(media)} m/s")
        ax.set_ylim(bottom=0)
        ax.set_ylabel("Velocidad (m/s)")
        ax.set_title("Velocidad del viento" if fluido == "viento" else "Velocidad de la corriente")
        ax.legend(loc="lower left", ncol=3)
        self.estilo(ax, formatoX=False)
        return fig

    # ------------------------------------------------------------------
    # 9.3 Valores promedio
    # ------------------------------------------------------------------
    def crearFigurasPerfilHorario(self, dfPerfil: pl.DataFrame) -> tuple:
        """(velocidad y temperatura por hora, densidad de potencia y densidad del aire por hora); solo viento."""
        horas = dfPerfil["Hora"].to_numpy()
        figuras = []
        for paneles in (
            [("VelocidadBuje_ms", "Velocidad (m/s)"), ("Temperatura_C", "Temperatura (°C)")],
            [("DensidadPotencia_Wm2", "Densidad de potencia (W/m²)"), ("Densidad_kgm3", "Densidad del aire (kg/m³)")],
        ):
            disponibles = [(c, e) for c, e in paneles if c in dfPerfil.columns]
            fig, ejes = self.nuevaFigura(filas=len(disponibles), altoExtra=0.75 * len(disponibles), sharex=True)
            ejes = np.atleast_1d(ejes)
            for ax, (columna, etiqueta) in zip(ejes, disponibles):
                ax.plot(horas, dfPerfil[columna].to_numpy(), color=AZUL, marker="o", markersize=5, linewidth=1.5)
                ax.set_ylabel(etiqueta)
                self.estilo(ax)
            ejes[-1].set_xlabel("Hora del día")
            ejes[-1].set_xticks(range(0, 24, 3))
            ejes[0].set_title("Perfil horario medio")
            figuras.append(fig)
        return tuple(figuras)

    def crearFiguraClimatologia(self, dfClimatologia: pl.DataFrame, mediaAnual: float, compacta: bool = False) -> Figure:
        """Media mensual con la banda de percentiles 10–90 y la media anual (agua)."""
        fig, ax = self.nuevaFigura(compacta)
        meses = dfClimatologia["Mes"].to_numpy()
        ax.fill_between(meses, dfClimatologia["P10_ms"].to_numpy(), dfClimatologia["P90_ms"].to_numpy(), color=AZUL, alpha=0.15, label="Percentiles 10–90")
        ax.plot(meses, dfClimatologia["Media_ms"].to_numpy(), color=AZUL, marker="o", markersize=5, label="Media mensual")
        ax.axhline(mediaAnual, color=GRIS, linestyle="--", linewidth=1, label=f"Media anual: {conComa(mediaAnual)} m/s")
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(MESES)
        ax.set_ylim(bottom=0)
        ax.set_ylabel("Velocidad (m/s)")
        ax.set_title("Climatología mensual de la corriente")
        ax.legend(loc="lower left", ncol=3)
        self.estilo(ax, formatoX=False)
        return fig

    # ------------------------------------------------------------------
    # 9.4 Rosa
    # ------------------------------------------------------------------
    def crearFiguraRosa(self, dfRosa: pl.DataFrame, rosa: RosaDirecciones, fluido: str) -> Figure:
        self.validarFluido(fluido)
        (ancho, _), fuente = self.tamanos[False]
        with matplotlib.rc_context({"font.size": fuente}):
            fig = Figure(figsize=(ancho, ancho * 0.62), layout="constrained")
            ax = fig.add_subplot(projection="polar")
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        angulos = np.radians(dfRosa["Centro_grados"].to_numpy())
        anchoBarra = np.radians(rosa.anchoSector) * 0.9
        base = np.zeros(len(angulos))
        for etiqueta, color in zip(rosa.etiquetasClases(), ESCALA_ROSA):
            valores = dfRosa[etiqueta].to_numpy()
            ax.bar(angulos, valores, width=anchoBarra, bottom=base, color=color, edgecolor="white", linewidth=0.5, label=etiqueta)
            base = base + valores
        ax.set_xticks(np.radians(np.arange(0, 360, 45)))
        ax.set_xticklabels(RosaDirecciones.nombresOchoRumbos)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g} %".replace(".", ",")))
        ax.legend(title="Velocidad (m/s)", loc="center left", bbox_to_anchor=(1.12, 0.5), frameon=False)
        predominante = RosaDirecciones.predominante(dfRosa)
        convencion = "dirección desde la que sopla" if fluido == "viento" else "dirección hacia la que fluye"
        ax.set_title(
            f"Rosa de {'vientos' if fluido == 'viento' else 'corrientes'} ({convencion})\n"
            f"Predominante: {predominante['direccion']:g}° con {conComa(predominante['porcentaje'], 1)} % del tiempo",
            fontsize=fuente,
        )
        return fig

    # ------------------------------------------------------------------
    # 9.5 Histograma con distribuciones
    # ------------------------------------------------------------------
    @staticmethod
    def anchoPorDefecto(fluido: str) -> float:
        return 0.5 if fluido == "viento" else 0.05

    @staticmethod
    def energiaPorIntervalo(discretizacion: dict, potencias, disponibilidad: float, ancho: float = None) -> pl.DataFrame:
        """Energía anual (MWh/año) por intervalo: los de la discretización (ancho None) o agrupados en intervalos de ancho dado."""
        v = discretizacion["velocidades"]
        energia = disponibilidad * 8760 * np.asarray(potencias) * discretizacion["probabilidades"] / 1e6
        if ancho is None:
            mitad = discretizacion["ancho"] / 2
            return pl.DataFrame({"Desde_ms": v - mitad, "Hasta_ms": v + mitad, "Energia_MWh": energia})
        indice = np.floor(v / ancho + 1e-9).astype(int)
        df = pl.DataFrame({"Indice": indice, "Energia_MWh": energia}).group_by("Indice").agg(pl.col("Energia_MWh").sum()).sort("Indice")
        return df.with_columns((pl.col("Indice") * ancho).alias("Desde_ms"), ((pl.col("Indice") + 1) * ancho).alias("Hasta_ms"))

    def crearFiguraHistograma(self, velocidad, weibull: DistribucionWeibull, velocidadArranque: float, fluido: str,
                              ancho: float = None, discretizacion: dict = None, potencias=None, disponibilidad: float = 1.0) -> Figure:
        """Histograma en densidad con Weibull y Rayleigh; panel inferior opcional con el aporte de cada intervalo a la energía."""
        self.validarFluido(fluido)
        ancho = ancho or self.anchoPorDefecto(fluido)
        v = np.asarray(velocidad, dtype=float)
        media = float(v.mean())
        conPanel = discretizacion is not None and potencias is not None
        fig, ejes = self.nuevaFigura(filas=2 if conPanel else 1, altoExtra=1.7 if conPanel else 1.0, sharex=conPanel)
        ax = np.atleast_1d(ejes)[0]
        bordes = np.arange(0, v.max() + ancho, ancho)
        ax.hist(v, bins=bordes, density=True, color=AZUL_CLARO, edgecolor="white", label="Datos")
        x = np.linspace(0, bordes[-1], 400)
        ax.plot(x, weibull.pdf(x), color=AZUL, linewidth=2,
                label=f"Weibull (k = {conComa(weibull.forma)}; c = {conComa(weibull.escala)} m/s)")
        ax.plot(x, pdfRayleigh(x, media), color=NARANJA, linestyle="--", linewidth=1.5, label="Rayleigh")
        ax.axvline(media, color=GRIS, linestyle="--", linewidth=1, label=f"Media: {conComa(media)} m/s")
        ax.axvline(velocidadArranque, color=GRIS, linestyle=":", linewidth=1, label="Arranque")
        ax.set_ylabel("Densidad de probabilidad (s/m)")
        ax.set_title("Distribución de la velocidad")
        ax.legend(loc="upper left")
        self.estilo(ax)
        if conPanel:
            axEnergia = np.atleast_1d(ejes)[1]
            df = self.energiaPorIntervalo(discretizacion, potencias, disponibilidad)
            total = df["Energia_MWh"].sum()
            anchoBarra = discretizacion["ancho"] * 0.9
            axEnergia.bar(df["Desde_ms"].to_numpy() + discretizacion["ancho"] / 2, 100 * df["Energia_MWh"].to_numpy() / total,
                          width=anchoBarra, color=AZUL)
            axEnergia.set_ylabel("Aporte a la energía (%)")
            axEnergia.set_xlabel("Velocidad (m/s)")
            self.estilo(axEnergia)
        else:
            ax.set_xlabel("Velocidad (m/s)")
        return fig

    # ------------------------------------------------------------------
    # 9.6 Energía por intervalo
    # ------------------------------------------------------------------
    def crearFiguraEnergiaIntervalos(self, discretizacion: dict, potenciaLibre, disponibilidad: float, fluido: str,
                                     velocidadArranque: float, velocidadCorte: float = None, potenciasEstela: dict = None,
                                     ancho: float = None) -> Figure:
        """Energía anual por intervalo (MWh/año); con estela, una serie por cada déficit distinto de cero.
        ancho None usa los intervalos de la discretización (Δv); un ancho dado agrupa los puntos en clases de ese ancho."""
        self.validarFluido(fluido)
        series = [("Turbina libre" if potenciasEstela else "Energía", potenciaLibre, AZUL)]
        colores = [NARANJA, "#b8541f", "#ffa36e"]
        for i, (deficit, potencias) in enumerate(sorted((potenciasEstela or {}).items())):
            series.append((f"Con estela (δ = {conComa(deficit)})", potencias, colores[i % len(colores)]))
        fig, ax = self.nuevaFigura()
        anchoIntervalo = ancho or discretizacion["ancho"]
        anchoBarra = anchoIntervalo * 0.9 / len(series)
        for i, (etiqueta, potencias, color) in enumerate(series):
            df = self.energiaPorIntervalo(discretizacion, potencias, disponibilidad, ancho)
            centros = df["Desde_ms"].to_numpy() + anchoIntervalo * 0.05 + anchoBarra * (i + 0.5)
            ax.bar(centros, df["Energia_MWh"].to_numpy(), width=anchoBarra, color=color, label=etiqueta)
        ax.axvline(velocidadArranque, color=GRIS, linestyle=":", linewidth=1, label="Arranque")
        if velocidadCorte is not None and velocidadCorte < discretizacion["velocidadMaxima"]:
            ax.axvline(velocidadCorte, color=GRIS, linestyle="--", linewidth=1, label="Corte")
        ax.set_xlabel("Velocidad (m/s)")
        ax.set_ylabel("Energía anual (MWh/año)")
        ax.set_title("Energía anual por intervalo de velocidad")
        ax.legend(loc="upper right")
        self.estilo(ax)
        return fig

    # ------------------------------------------------------------------
    # 9.7 Disposición del parque
    # ------------------------------------------------------------------
    def crearFiguraDisposicion(self, coordenadas, diametro: float, constanteDecaimiento: float, deficits,
                               direccionDiseno: float, titulo: str = "", limites: tuple = None) -> Figure:
        """Vista en planta en el sistema del viento (múltiplos de D), con las estelas y el déficit de cada turbina."""
        xy = np.asarray(coordenadas, dtype=float) / diametro
        deficits = np.asarray(deficits, dtype=float)
        fig, ax = self.nuevaFigura(altoExtra=1.25)
        finalX = xy[:, 0].max() + 3
        for x0, y0 in xy:
            x = np.linspace(x0, finalX, 50)
            mitad = (1 + 2 * constanteDecaimiento * (x - x0)) / 2
            ax.plot(x, y0 + mitad, color=GRIS, linewidth=0.6, alpha=0.7)
            ax.plot(x, y0 - mitad, color=GRIS, linewidth=0.6, alpha=0.7)
        libres = deficits <= 1e-12
        ax.scatter(xy[libres, 0], xy[libres, 1], s=80, color=AZUL, zorder=3, label="Sin estela")
        if (~libres).any():
            ax.scatter(xy[~libres, 0], xy[~libres, 1], s=80, color=NARANJA, zorder=3, label="Afectada por estela")
            for (x, y), d in zip(xy[~libres], deficits[~libres]):
                ax.annotate(f"δ = {conComa(d)}", (x, y), xytext=(6, 6), textcoords="offset points")
        ax.annotate("", xy=(1.5, xy[:, 1].max() + 1.5), xytext=(-0.5, xy[:, 1].max() + 1.5),
                    arrowprops=dict(arrowstyle="-|>", color=GRIS, linewidth=1.5))
        ax.text(-0.5, xy[:, 1].max() + 1.9, f"Viento desde {conComa(direccionDiseno, 0)}°", color=GRIS)
        if limites is None:
            limites = ((-1.5, finalX + 0.5), (xy[:, 1].min() - 2.0, xy[:, 1].max() + 2.6))
        ax.set_xlim(*limites[0])
        ax.set_ylim(*limites[1])
        ax.set_xlabel("Distancia a favor del viento (D)")
        ax.set_ylabel("Distancia transversal (D)")
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(titulo or "Disposición del parque y estelas")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
        self.estilo(ax)
        return fig

    # ------------------------------------------------------------------
    # Juego completo de figuras de un análisis
    # ------------------------------------------------------------------
    def figurasResultados(self, resultados: dict, turbina, fluido: str) -> dict:
        """{nombre: Figure} con las figuras de la sección 9 para los resultados de AnalisisEolico o AnalisisCorrientes."""
        self.validarFluido(fluido)
        serie = resultados["serie"]
        columnaFecha, columnaVelocidad = ("FechaHora", "VelocidadBuje_ms") if fluido == "viento" else ("Fecha", "Velocidad_ms")
        velocidad = serie[columnaVelocidad].to_numpy()
        densidad = resultados["estadisticos"]["densidad"]
        discretizacion = resultados["discretizacion"]
        potencias = turbina.potencia(discretizacion["velocidades"], densidad)
        figuras = {"serie": self.crearFiguraSerie(serie[columnaFecha], velocidad, fluido)}
        if "perfilHorario" in resultados:
            figuras["perfilHorarioVelocidad"], figuras["perfilHorarioPotencia"] = self.crearFigurasPerfilHorario(resultados["perfilHorario"])
        if "climatologia" in resultados:
            figuras["climatologia"] = self.crearFiguraClimatologia(resultados["climatologia"], resultados["estadisticos"]["velocidadMedia"])
        if "rosa" in resultados:
            rosa = RosaDirecciones(resultados["rosa"].height, resultados["clasesRosa"])
            figuras["rosa"] = self.crearFiguraRosa(resultados["rosa"], rosa, fluido)
        figuras["histograma"] = self.crearFiguraHistograma(
            velocidad, resultados["distribucion"], turbina.velocidadArranque, fluido,
            discretizacion=discretizacion, potencias=potencias, disponibilidad=turbina.disponibilidad,
        )
        potenciasEstela = {}
        for parque in resultados.get("parques", {}).values():
            for deficit in np.unique(np.round(parque["deficits"], 6)):
                if deficit > 0:
                    potenciasEstela[float(deficit)] = turbina.potencia(discretizacion["velocidades"] * (1 - deficit), densidad)
        figuras["energiaIntervalos"] = self.crearFiguraEnergiaIntervalos(
            discretizacion, potencias, turbina.disponibilidad, fluido, turbina.velocidadArranque, turbina.velocidadCorte,
            potenciasEstela or None,
        )
        for nombre, parque in resultados.get("parques", {}).items():
            figuras[f"disposicion_{nombre}"] = self.crearFiguraDisposicion(
                parque["coordenadas"], turbina.diametro, resultados["constanteDecaimiento"], parque["deficits"],
                resultados.get("direccionPredominante", {}).get("direccion", 0), f"Disposición en {nombre}",
            )
        return figuras

    # ------------------------------------------------------------------
    def guardarFigura(self, fig: Figure, nombreArchivo: str) -> list:
        if self.carpetaSalidas is None:
            raise ValueError("No se indicó la carpeta de salidas del graficador.")
        return Graficos.guardarFigura(fig, self.carpetaSalidas, nombreArchivo, self.resolucion)

    @classmethod
    def figuraABytes(cls, fig: Figure, formato: str) -> bytes:
        return Graficos.figuraABytes(fig, formato, cls.resolucion)
