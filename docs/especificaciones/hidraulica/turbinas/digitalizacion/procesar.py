"""Convierte la digitalización en ajustes en unidades reales y dibuja el gráfico limpio.

Uso: python procesar.py <carpetaSalida>
Lee puntos_<curva>.csv y curvasDigitalizadas.csv de la carpeta y genera:
- ajustesUnidadesReales.json: polinomios en x = ns/100, en las unidades de cada magnitud
- aguera2001CurvasDisenoNs.png / .svg: gráfico limpio en paneles
"""
import csv
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

carpeta = sys.argv[1]
aUnidad = {
    "rendimiento": lambda r: 0.98 + (r - 2.4) * 0.2,
    "alfa1": lambda r: (r - 2.2) * 100,
    "alabesFrancis": lambda r: 18 + (r - 1.7) * 20,
    "alabesHelice": lambda r: 4 + (r - 0.4) * 10,
    "relacion": lambda r: r,
}
ajustesPixel = json.load(open(f"{carpeta}/ajustes.json", encoding="utf-8"))["curvas"]

# --- Polinomios en x = ns/100 y en unidades reales ---
ajustes = {}
for nombre, info in ajustesPixel.items():
    if info["grado"] is None:
        continue
    puntos = np.loadtxt(f"{carpeta}/puntos_{nombre}.csv", delimiter=",", skiprows=1)
    x = puntos[:, 0] / 100
    y = aUnidad[info["eje"]](puntos[:, 1])
    coef = np.polyfit(x, y, info["grado"])
    residuo = y - np.polyval(coef, x)
    ajustes[nombre] = {
        "descripcion": info["descripcion"],
        "unidad": info["unidad"],
        "nsMin": info["nsMin"],
        "nsMax": info["nsMax"],
        "variable": "x = ns/100",
        "coeficientesDeMayorAMenorGrado": [float(f"{c:.6g}") for c in coef],
        "errorRms": float(f"{np.sqrt((residuo ** 2).mean()):.3g}"),
        "errorMax": float(f"{np.abs(residuo).max():.3g}"),
    }

# Rectas de la hélice/Kaplan entre valores redondos de los extremos (ns 400 a 900)
rectasHelice = {
    "alabesHelice": (400, 7.0, 900, 4.0),
    "BDHelice": (400, 0.36, 900, 0.40),
    "Ca2Helice": (400, 0.20, 900, 0.38),
}
for nombre, (a, va, b, vb) in rectasHelice.items():
    puntos = np.loadtxt(f"{carpeta}/puntos_{nombre}.csv", delimiter=",", skiprows=1)
    y = aUnidad[ajustesPixel[nombre]["eje"]](puntos[:, 1])
    pendiente = (vb - va) / (b - a)
    residuo = y - (va + pendiente * (puntos[:, 0] - a))
    ajustes[nombre]["rectaExtremos"] = {
        "formula": f"{va} + {pendiente:.6g}·(ns − {a})",
        "pendiente": pendiente,
        "ordenada": va - pendiente * a,
        "errorRms": float(f"{np.sqrt((residuo ** 2).mean()):.3g}"),
        "errorMax": float(f"{np.abs(residuo).max():.3g}"),
    }

json.dump(ajustes, open(f"{carpeta}/ajustesUnidadesReales.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

# --- Tabla final a partir de los ajustes (curvas suaves) cada 10 de ns ---
# Hélice/Kaplan: rectas entre valores redondos de los extremos; demás: polinomio ajustado.
series = {}
filasTabla = []
for nombre, info in ajustes.items():
    nsMalla = np.unique(np.concatenate([[info["nsMin"]], np.arange(np.ceil(info["nsMin"] / 10) * 10, info["nsMax"], 10), [info["nsMax"]]]))
    if "rectaExtremos" in info:
        nsMalla = np.arange(400, 901, 10.0)
        valores = info["rectaExtremos"]["ordenada"] + info["rectaExtremos"]["pendiente"] * nsMalla
        metodo = "recta entre extremos"
    else:
        valores = np.polyval(info["coeficientesDeMayorAMenorGrado"], nsMalla / 100)
        metodo = f"polinomio de grado {len(info['coeficientesDeMayorAMenorGrado']) - 1}"
    series[nombre] = np.column_stack([nsMalla, valores])
    filasTabla += [(nombre, info["descripcion"], round(float(n), 1), round(float(v), 4), info["unidad"], metodo) for n, v in zip(nsMalla, valores)]
puntosPelton = np.loadtxt(f"{carpeta}/puntos_rendimientoPelton.csv", delimiter=",", skiprows=1)
valoresPelton = aUnidad["rendimiento"](puntosPelton[:, 1])
series["rendimientoPelton"] = np.column_stack([puntosPelton[:, 0], valoresPelton])
filasTabla += [("rendimientoPelton", "Rendimiento η*, Pelton de un inyector (aproximado)", round(float(n), 1), round(float(v), 4), "—", "puntos digitalizados")
               for n, v in zip(puntosPelton[:, 0], valoresPelton)]
with open(f"{carpeta}/aguera2001CurvasDisenoNs.csv", "w", encoding="utf-8", newline="") as archivo:
    escritor = csv.writer(archivo)
    escritor.writerow(["curva", "descripcion", "ns", "valor", "unidad", "metodo"])
    escritor.writerows(filasTabla)

# --- Gráfico limpio en paneles (un eje por panel) ---
colores = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
tinta, tintaSecundaria, rejilla = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#b8b8b8", "axes.labelcolor": tinta,
                     "xtick.color": tintaSecundaria, "ytick.color": tintaSecundaria, "axes.titleweight": "bold",
                     "axes.titlesize": 11, "axes.titlecolor": tinta})
fig = plt.figure(figsize=(14, 9.5), facecolor="white")
malla = fig.add_gridspec(2, 3, hspace=0.38, wspace=0.42)
panelRendimiento = fig.add_subplot(malla[0, 0:2])
panelAlfa = fig.add_subplot(malla[0, 2])
panelAlabes = fig.add_subplot(malla[1, 0])
panelFrancis = fig.add_subplot(malla[1, 1])
panelHelice = fig.add_subplot(malla[1, 2])


def dibujar(ax, curvas, titulo, etiquetaY, limitesX, formato="{:.2f}"):
    for i, (nombre, etiqueta) in enumerate(curvas):
        datos = series[nombre]
        ax.plot(datos[:, 0], datos[:, 1], color=colores[i], linewidth=2, label=etiqueta, solid_capstyle="round")
        if len(curvas) > 1:
            ax.annotate(etiqueta, xy=(datos[-1, 0], datos[-1, 1]), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=9, color=tinta)
    ax.set_title(titulo, loc="left")
    ax.set_xlabel("Velocidad específica ns")
    ax.set_ylabel(etiquetaY)
    ax.set_xlim(*limitesX)
    ax.grid(True, color=rejilla, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: formato.format(v).replace(".", ",")))
    if len(curvas) > 1:
        ax.legend(frameon=False, fontsize=9, loc="best")


dibujar(panelRendimiento, [("rendimientoPelton", "Pelton (1 inyector)"), ("rendimientoFrancis", "Francis"),
                           ("rendimientoHelice", "Hélice / Kaplan")],
        "Rendimiento óptimo η*", "η*", (0, 1000))
panelRendimiento.set_ylim(0.82, 0.98)
for limite in (450,):
    panelRendimiento.axvline(limite, color="#b8b8b8", linewidth=1, linestyle=":")
panelRendimiento.text(225, 0.825, "turbinas Francis", ha="center", color=tintaSecundaria, fontsize=9)
panelRendimiento.text(675, 0.825, "turbinas hélice / Kaplan", ha="center", color=tintaSecundaria, fontsize=9)

dibujar(panelAlfa, [("alfa1Francis", "α1*")], "Ángulo α1* (Francis)", "α1* (°)", (0, 500), "{:.0f}")
panelAlfa.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5))
dibujar(panelAlabes, [("alabesFrancis", "Francis"), ("alabesHelice", "Hélice / Kaplan")],
        "Número de álabes z", "z", (0, 1000), "{:.0f}")
panelAlabes.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(2))
dibujar(panelFrancis, [("DtD1Francis", "Dt/D1"), ("D2D1Francis", "≈D2/D1"), ("U1Francis", "U1*"),
                       ("BD1Francis", "B/D1"), ("BDdFrancis", "B/Dd")],
        "Relaciones de la Francis", "Relación adimensional", (0, 560))
dibujar(panelHelice, [("BDHelice", "B/D"), ("Ca2Helice", "Ca²")],
        "Relaciones de la hélice / Kaplan", "Relación adimensional", (350, 1000))
panelHelice.axhspan(0.4, 0.5, xmin=(400 - 350) / 650, xmax=(900 - 350) / 650, color="#257de0", alpha=0.08)
panelHelice.text(650, 0.45, "Di/D = 0,4 a 0,5", ha="center", va="center", color=tintaSecundaria, fontsize=9)
panelHelice.set_ylim(0.15, 0.55)
panelFrancis.get_legend().remove()

fig.suptitle("Relaciones de diseño en función de la velocidad específica", x=0.07, ha="left", fontsize=14,
             fontweight="bold", color=tinta, y=0.985)
fig.text(0.07, 0.935, "Digitalizado de Agüera Soriano, J. (2001). Mecánica de fluidos incompresibles y turbomáquinas "
         "hidráulicas. Ciencia 3.  ns = n·√Pe(CV) / H^1,25, con n en rpm y H en m.",
         ha="left", fontsize=9, color=tintaSecundaria)
fig.subplots_adjust(left=0.07, right=0.95, top=0.89, bottom=0.07)
for formato in ("png", "svg"):
    fig.savefig(f"{carpeta}/aguera2001CurvasDisenoNs.{formato}", dpi=200, facecolor="white")
print(json.dumps({k: {kk: v[kk] for kk in ("coeficientesDeMayorAMenorGrado", "errorRms", "nsMin", "nsMax")} | ({"recta": v["rectaExtremos"]} if "rectaExtremos" in v else {}) for k, v in ajustes.items()}, indent=1, ensure_ascii=False))
