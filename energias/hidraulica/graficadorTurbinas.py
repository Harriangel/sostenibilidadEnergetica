"""Gráficas del diseño de turbinas (API Figure de matplotlib, sin pyplot)."""
from pathlib import Path

import numpy as np
import polars as pl
from matplotlib.figure import Figure

from energias.comun.graficos import Graficos
from energias.hidraulica.curvasAguera import CurvasDisenoAguera
from energias.hidraulica.seleccionTurbina import SeleccionTurbina


class GraficadorTurbinas:
    """Selección por velocidad específica, curvas de Agüera Soriano y triángulos de velocidad."""

    coloresFamilia = {"Ossberger": "#7a6f9b", "Pelton": "#0d7680", "Francis": "#c8553d", "Kaplan": "#2a6fb0"}
    coloresVectores = {"u": "#555555", "v": "#c8553d", "w": "#0d7680"}

    def __init__(self, carpetaSalidas: Path = None):
        # La carpeta se crea al guardar, no al construir el graficador
        self.carpetaSalidas = Path(carpetaSalidas) if carpetaSalidas is not None else None

    def crearFiguraSeleccion(self, velocidadEspecifica: float, alturaNeta: float) -> Figure:
        """Rangos de ns de cada tipo (escala logarítmica), con las candidatas resaltadas y el ns marcado."""
        tabla = SeleccionTurbina.tablaTipos
        candidatas = set(SeleccionTurbina.candidatas(velocidadEspecifica, alturaNeta)["Tipo"].to_list())
        fig = Figure(figsize=(10, 6))
        ax = fig.subplots()
        for posicion, (tipo, familia, _, nsMin, nsMax, hMin, hMax) in enumerate(reversed(tabla)):
            esCandidata = tipo in candidatas
            ax.barh(posicion, nsMax - nsMin, left=nsMin, height=0.62, color=self.coloresFamilia[familia],
                    alpha=0.95 if esCandidata else 0.25, edgecolor="black" if esCandidata else "none", linewidth=1.2)
            salto = f"H {hMin:g}–{hMax:g} m" if hMin is not None else f"H ≤ {hMax:g} m"
            ax.text(nsMax * 1.06, posicion, salto, va="center", fontsize=8, color="#555555")
        ax.set_yticks(range(len(tabla)))
        ax.set_yticklabels([fila[0] for fila in reversed(tabla)], fontsize=9)
        ax.axvline(velocidadEspecifica, color="black", linestyle="--", linewidth=1.5)
        ax.text(velocidadEspecifica, len(tabla) - 0.35, f" ns = {velocidadEspecifica:.1f}", fontsize=10, fontweight="bold", va="bottom")
        ax.set_xscale("log")
        ax.set_xlim(8, 3000)
        ax.set_ylim(-0.6, len(tabla) + 0.2)
        ax.xaxis.set_major_formatter(Graficos.formatoGeneral())
        ax.set_xlabel("Velocidad específica ns = n·√Pe(CV) / H^1,25")
        ax.set_title(f"Selección del tipo de turbina (H = {alturaNeta:.1f} m)")
        ax.grid(True, axis="x", which="both", alpha=0.3)
        return fig

    def crearFiguraCurvasAguera(self, velocidadEspecifica: float, familia: str = None) -> Figure:
        """Rendimiento η* de cada tipo y relaciones de diseño de la familia, con el ns marcado (Agüera Soriano, 2001)."""
        fig = Figure(figsize=(12, 5.2))
        axRendimiento, axRelaciones = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.15, 1]})
        for curva, etiqueta, color in (
            ("rendimientoPelton", "Pelton (1 inyector)", self.coloresFamilia["Pelton"]),
            ("rendimientoFrancis", "Francis", self.coloresFamilia["Francis"]),
            ("rendimientoHelice", "Hélice / Kaplan", self.coloresFamilia["Kaplan"]),
        ):
            tabla = CurvasDisenoAguera.tablaCurva(curva, paso=2.0)
            axRendimiento.plot(tabla["ns"].to_numpy(), tabla["valor"].to_numpy(), color=color, linewidth=2, label=etiqueta)
        axRendimiento.axvline(velocidadEspecifica, color="black", linestyle="--", linewidth=1.2, label=f"ns = {velocidadEspecifica:.1f}")
        axRendimiento.set_xlim(0, 1000)
        axRendimiento.set_ylim(0.82, 0.98)
        axRendimiento.set_title("Rendimiento óptimo η*")
        axRendimiento.set_xlabel("Velocidad específica ns")
        axRendimiento.set_ylabel("η*")
        axRendimiento.grid(True, alpha=0.3)
        axRendimiento.legend(fontsize=9, loc="lower center")

        if familia == "Kaplan":
            curvas = [("BDHelice", "B/D"), ("Ca2Helice", "Ca²")]
            titulo, limites = "Relaciones de la hélice / Kaplan", (350, 950)
        elif familia == "Francis":
            curvas = [("DtD1Francis", "Dt/D1"), ("D2D1Francis", "≈D2/D1"), ("U1Francis", "U1*"), ("BD1Francis", "B/D1"), ("BDdFrancis", "B/Dd")]
            titulo, limites = "Relaciones de la Francis", (0, 520)
        else:
            curvas, titulo, limites = [], "Sin relaciones de diseño en el gráfico para este tipo", (0, 1000)
        colores = ["#2a6fb0", "#c8553d", "#0d7680", "#b08900", "#7a6f9b"]
        for (curva, etiqueta), color in zip(curvas, colores):
            tabla = CurvasDisenoAguera.tablaCurva(curva, paso=2.0)
            axRelaciones.plot(tabla["ns"].to_numpy(), tabla["valor"].to_numpy(), color=color, linewidth=2, label=etiqueta)
            if CurvasDisenoAguera.valor(curva, velocidadEspecifica)["dentroRango"]:
                valor = CurvasDisenoAguera.evaluar(curva, velocidadEspecifica)
                axRelaciones.plot(velocidadEspecifica, valor, marker="o", color=color, markersize=7)
                axRelaciones.annotate(f"{valor:.3f}", (velocidadEspecifica, valor), xytext=(6, 4), textcoords="offset points", fontsize=8)
        axRelaciones.axvline(velocidadEspecifica, color="black", linestyle="--", linewidth=1.2)
        axRelaciones.set_xlim(*limites)
        axRelaciones.set_title(titulo)
        axRelaciones.set_xlabel("Velocidad específica ns")
        axRelaciones.set_ylabel("Relación adimensional")
        axRelaciones.grid(True, alpha=0.3)
        if curvas:
            axRelaciones.legend(fontsize=9, loc="best")
        fig.suptitle("Relaciones de diseño según la velocidad específica (digitalizado de Agüera Soriano, 2001)", fontsize=11, x=0.02, ha="left")
        fig.subplots_adjust(top=0.86, wspace=0.25)
        return fig

    def dibujarTriangulo(self, ax, titulo: str, arrastre: float, absoluta: tuple, nombres: tuple) -> None:
        """Triángulo v = u + w: u sobre el eje x desde el origen, v desde el origen y w desde la punta de u."""
        nombreU, nombreV, nombreW = nombres
        vx, vy = absoluta
        colineal = abs(vy) < 1e-9 * max(abs(vx), 1)
        desfase = -0.06 * max(abs(vx), arrastre) if colineal else 0.0
        flecha = dict(arrowstyle="-|>", linewidth=2, mutation_scale=16)
        ax.annotate("", xy=(arrastre, 0), xytext=(0, 0), arrowprops={**flecha, "color": self.coloresVectores["u"]})
        # Si los tres vectores son colineales, v se dibuja por encima y w por debajo de u
        ax.annotate("", xy=(vx, vy - desfase), xytext=(0, -desfase), arrowprops={**flecha, "color": self.coloresVectores["v"]})
        ax.annotate("", xy=(vx, vy + desfase), xytext=(arrastre, desfase), arrowprops={**flecha, "color": self.coloresVectores["w"]})
        relativa = float(np.hypot(vx - arrastre, vy))
        caja = dict(facecolor="white", edgecolor="none", alpha=0.8, pad=1)
        ax.text(arrastre / 2, -abs(desfase) * 0.2 - 0.04 * max(abs(vx), arrastre, abs(vy)), f"{nombreU} = {arrastre:.2f}", ha="center", va="top",
                color=self.coloresVectores["u"], fontsize=9, bbox=caja)
        ax.text(vx / 2, vy / 2 - desfase, f"{nombreV} = {np.hypot(vx, vy):.2f}", ha="right" if vx >= 0 else "left", va="bottom",
                color=self.coloresVectores["v"], fontsize=9, bbox=caja)
        ax.text((arrastre + vx) / 2, vy / 2 + desfase, f"{nombreW} = {relativa:.2f}", ha="left", va="top" if colineal else "center",
                color=self.coloresVectores["w"], fontsize=9, bbox=caja)
        extension = max(abs(vx), arrastre, abs(vy), 1e-6)
        ax.set_xlim(min(0, vx, arrastre) - 0.15 * extension, max(0, vx, arrastre) + 0.15 * extension)
        ax.set_ylim(min(0, vy, desfase) - 0.2 * extension, max(0, vy) + 0.2 * extension)
        ax.set_aspect("equal")
        ax.set_title(titulo, fontsize=10)
        ax.axis("off")

    def crearFiguraTriangulos(self, triangulos: list, titulo: str) -> Figure:
        """triangulos: [(título, u, (vx, vy), (nombreU, nombreV, nombreW))] en m/s."""
        fig = Figure(figsize=(5.2 * len(triangulos), 4.6))
        ejes = fig.subplots(1, len(triangulos))
        ejes = np.atleast_1d(ejes)
        for ax, (subtitulo, arrastre, absoluta, nombres) in zip(ejes, triangulos):
            self.dibujarTriangulo(ax, subtitulo, arrastre, absoluta, nombres)
        fig.suptitle(f"{titulo} (m/s; v = u + w)", fontsize=11)
        return fig

    def crearFiguraTriangulosPelton(self, resultados: dict) -> Figure:
        u, v1, v2 = resultados["velocidadArrastre"], resultados["velocidadChorro"], resultados["velocidadSalida"]
        return self.crearFiguraTriangulos(
            [("Entrada (α1 = 0°)", u, (v1, 0.0), ("u1", "v1", "w1")),
             (f"Salida (α2 = 90°, β2 = {resultados['anguloSalidaRelativo']:.1f}°)", u, (0.0, v2), ("u2", "v2", "w2"))],
            "Triángulos de velocidad de la Pelton",
        )

    def crearFiguraTriangulosFrancis(self, resultados: dict) -> Figure:
        return self.crearFiguraTriangulos(
            [(f"Entrada (β1 = 90°, α1 = {resultados['anguloEntradaAbsoluto']:.1f}°)", resultados["velocidadArrastreEntrada"],
              (resultados["velocidadArrastreEntrada"], resultados["velocidadMeridianaEntrada"]), ("u1", "v1", "w1")),
             (f"Salida (α2 = 90°, β2 = {resultados['anguloSalidaRelativo']:.1f}°)", resultados["velocidadArrastreSalida"],
              (0.0, resultados["velocidadMeridianaSalida"]), ("u2", "v2", "w2"))],
            "Triángulos de velocidad de la Francis",
        )

    def guardarFigura(self, fig: Figure, nombreArchivo: str) -> list:
        if self.carpetaSalidas is None:
            raise ValueError("No se indicó la carpeta de salidas del graficador.")
        return Graficos.guardarFigura(fig, self.carpetaSalidas, nombreArchivo)

    @staticmethod
    def figuraABytes(fig: Figure, formato: str) -> bytes:
        return Graficos.figuraABytes(fig, formato)
