"""Digitaliza las curvas del gráfico de diseño de Agüera Soriano (2001).

Uso: python digitalizar.py <imagen> <carpetaSalida>

Calibra los ejes con la cuadrícula, sigue cada curva columna por columna (ignorando la
línea verde añadida a mano), quita atípicos, suaviza y genera:
- puntos_<curva>.csv: puntos digitalizados (ns, valor en el eje izquierdo)
- curvasDigitalizadas.csv: tabla final por curva, en las unidades de su eje
- ajustes.json: calibración, ajustes polinómicos y su error
- superposicion.png: curvas digitalizadas en rojo sobre el gráfico original
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

rutaImagen, carpetaSalida = sys.argv[1], sys.argv[2]
imagen = Image.open(rutaImagen).convert("RGB")
rgb = np.array(imagen).astype(int)
gris = np.array(imagen.convert("L")).astype(int)
verde = (rgb[..., 1] - rgb[..., 0] > 40) & (rgb[..., 1] > 150)
oscuro = (gris < 70) & ~verde

# --- Calibración con las líneas de la cuadrícula ---
columnasCuadricula = [123, 151, 178, 206, 234, 261, 290, 317, 345, 373, 401, 429, 456, 485, 513, 541, 569, 597, 624]
filasCuadricula = [13, 41, 69, 96, 124, 152, 179, 206, 234, 262, 289, 317, 345, 372, 400, 427, 455, 482, 510, 537, 565, 592, 620, 647, 675, 703]
ax, bx = np.polyfit(np.arange(0, 901, 50), columnasCuadricula, 1)
ay, by = np.polyfit(np.round(np.arange(2.5, -0.01, -0.1), 2), filasCuadricula, 1)
errorCalibracionX = np.abs(np.polyval([ax, bx], np.arange(0, 901, 50)) - columnasCuadricula).max()
errorCalibracionY = np.abs(np.polyval([ay, by], np.round(np.arange(2.5, -0.01, -0.1), 2)) - filasCuadricula).max()


def nsAPx(ns):
    return ax * ns + bx


def pxANs(px):
    return (px - bx) / ax


def relAPy(rel):
    return ay * rel + by


def pyARel(py):
    return (py - by) / ay


# --- Ejes del gráfico: conversión de la relación del eje izquierdo a cada magnitud ---
ejes = {
    "rendimiento": (lambda r: 0.98 + (r - 2.4) * 0.2, "—"),
    "alfa1": (lambda r: (r - 2.2) * 100, "°"),
    "alabesFrancis": (lambda r: 18 + (r - 1.7) * 20, "álabes"),
    "alabesHelice": (lambda r: 4 + (r - 0.4) * 10, "álabes"),
    "relacion": (lambda r: r, "—"),
}

# --- Curvas: (descripción, eje, grado del ajuste, guía (ns, relación del eje izquierdo)) ---
curvas = {
    "alfa1Francis": ("Ángulo α1* del distribuidor, Francis", "alfa1", 3,
                     [(53, 2.30), (150, 2.372), (250, 2.425), (350, 2.461), (446, 2.481)]),
    "rendimientoFrancis": ("Rendimiento η* = η(ns), Francis", "rendimiento", 4,
                           [(53, 1.90), (75, 2.04), (100, 2.122), (200, 2.238), (250, 2.247), (300, 2.238),
                            (350, 2.21), (400, 2.129), (450, 2.109), (470, 2.091), (490, 2.063), (508, 2.044)]),
    "rendimientoHelice": ("Rendimiento η* = η(ns), hélice/Kaplan", "rendimiento", 3,
                          [(403, 2.30), (450, 2.283), (600, 2.21), (800, 2.04), (896, 1.815)]),
    "alabesFrancis": ("Número de álabes z, Francis", "alabesFrancis", 1, [(53, 1.70), (446, 1.40)]),
    "DtD1Francis": ("Dt/D1, Francis", "relacion", 3,
                    [(55, 0.61), (100, 0.786), (150, 0.924), (200, 1.015), (300, 1.205), (350, 1.282),
                     (400, 1.343), (450, 1.399), (470, 1.419)]),
    "D2D1Francis": ("≈D2/D1, Francis", "relacion", 3,
                    [(53, 0.307), (100, 0.454), (150, 0.594), (250, 0.80), (350, 0.975), (446, 1.00)]),
    "U1Francis": ("U1* (coeficiente de velocidad periférica), Francis", "relacion", 3,
                  [(53, 0.679), (100, 0.716), (200, 0.77), (300, 0.80), (446, 0.821)]),
    "BD1Francis": ("B/D1, Francis", "relacion", 2, [(53, 0.075), (150, 0.193), (250, 0.345), (350, 0.527), (446, 0.703)]),
    "BDdFrancis": ("B/Dd, Francis", "relacion", 3, [(53, 0.075), (150, 0.193), (250, 0.293), (350, 0.351), (446, 0.40)]),
    "alabesHelice": ("Número de álabes z, hélice/Kaplan", "alabesHelice", 1, [(403, 0.70), (896, 0.40)]),
    "BDHelice": ("B/D, hélice/Kaplan", "relacion", 1, [(403, 0.36), (896, 0.40)]),
    "Ca2Helice": ("Coeficiente Ca², hélice/Kaplan", "relacion", 1, [(403, 0.20), (896, 0.38)]),
}
ventanaPx = 6
# Tramos de ns tapados por las etiquetas de texto del gráfico: no se leen; se interpolan
tramosExcluidos = {"rendimientoFrancis": [(280, 400)], "D2D1Francis": [(315, 395)]}


def buscarPunto(columna, yEsperado):
    """Centro del grupo de píxeles oscuros más cercano a yEsperado en la columna."""
    filas = np.where(oscuro[:, columna])[0]
    filas = filas[np.abs(filas - yEsperado) <= ventanaPx]
    if filas.size == 0:
        return None
    grupos = np.split(filas, np.where(np.diff(filas) > 1)[0] + 1)
    grupo = min(grupos, key=lambda g: abs(g.mean() - yEsperado))
    if grupo.size > 6:  # texto o cruce de curvas: no es fiable
        return None
    return float(grupo.mean())


columnasCuadriculaSet = set()
for c in columnasCuadricula:
    columnasCuadriculaSet.update({c - 1, c, c + 1})

resultados, tablas, trazos = {}, [], {}
for nombre, (descripcion, eje, grado, guia) in curvas.items():
    nsGuia, relGuia = np.array(guia, dtype=float).T
    puntos = []
    for columna in range(int(np.ceil(nsAPx(nsGuia[0]))), int(nsAPx(nsGuia[-1])) + 1):
        if columna in columnasCuadriculaSet:
            continue
        ns = pxANs(columna)
        if any(a <= ns <= b for a, b in tramosExcluidos.get(nombre, [])):
            continue
        yGuia = relAPy(np.interp(ns, nsGuia, relGuia))
        y = buscarPunto(columna, yGuia)
        if y is not None:
            puntos.append((ns, pyARel(y)))
    puntos = np.array(puntos)

    # Quitar atípicos respecto a una mediana móvil
    mediana = np.array([np.median(puntos[max(0, i - 6):i + 7, 1]) for i in range(len(puntos))])
    puntos = puntos[np.abs(puntos[:, 1] - mediana) <= 0.012]

    # Ajuste polinómico (en ns) con su error, en unidades de la relación del eje izquierdo
    coef = np.polyfit(puntos[:, 0], puntos[:, 1], grado)
    residuo = puntos[:, 1] - np.polyval(coef, puntos[:, 0])

    # Tabla suavizada: regresión cuadrática local en una malla de ns (ventana de ±25 ns,
    # ampliada hasta reunir puntos a ambos lados donde hay tramos excluidos)
    convertir, unidad = ejes[eje]
    nsMin, nsMax = puntos[:, 0].min(), puntos[:, 0].max()
    malla = np.unique(np.concatenate([[nsMin], np.arange(np.ceil(nsMin / 10) * 10, nsMax, 10), [nsMax]]))
    suavizado = []
    for n in malla:
        ancho = 25
        while True:
            cerca = puntos[np.abs(puntos[:, 0] - n) <= ancho]
            ladoIzq, ladoDer = (cerca[:, 0] < n).sum(), (cerca[:, 0] > n).sum()
            extremo = n <= nsMin + 1 or n >= nsMax - 1
            if len(cerca) >= 10 and (extremo or (ladoIzq >= 3 and ladoDer >= 3)):
                break
            ancho += 10
        c = np.polyfit(cerca[:, 0] - n, cerca[:, 1], 2)
        suavizado.append(c[-1])
    suavizado = np.array(suavizado)
    for n, r in zip(malla, suavizado):
        tablas.append((nombre, descripcion, round(float(n), 1), round(float(convertir(r)), 4), unidad))
    trazos[nombre] = (malla, suavizado)

    np.savetxt(f"{carpetaSalida}/puntos_{nombre}.csv", puntos, delimiter=",", header="ns,relacionEjeIzquierdo", comments="", fmt="%.4f")
    resultados[nombre] = {
        "descripcion": descripcion,
        "eje": eje,
        "unidad": unidad,
        "nsMin": round(float(nsMin), 1),
        "nsMax": round(float(nsMax), 1),
        "puntos": int(len(puntos)),
        "grado": grado,
        "coeficientesRelacion": coef.tolist(),
        "errorMaxAjusteRelacion": round(float(np.abs(residuo).max()), 4),
        "errorRmsAjusteRelacion": round(float(np.sqrt((residuo ** 2).mean())), 4),
    }

# --- Pelton un inyector: envolvente superior del arco ---
puntosPelton = []
filaArriba, filaAbajo = int(relAPy(1.93)), int(relAPy(1.705))
for columna in range(int(nsAPx(10)), int(nsAPx(40))):
    filas = np.where(oscuro[filaArriba:filaAbajo, columna])[0]
    if filas.size:
        puntosPelton.append((pxANs(columna), pyARel(filas.min() + filaArriba)))
puntosPelton = np.array(puntosPelton)
np.savetxt(f"{carpetaSalida}/puntos_rendimientoPelton.csv", puntosPelton, delimiter=",", header="ns,relacionEjeIzquierdo", comments="", fmt="%.4f")
for n, r in puntosPelton:
    tablas.append(("rendimientoPelton", "Rendimiento η*, Pelton de un inyector", round(float(n), 1), round(float(ejes["rendimiento"][0](r)), 4), "—"))
trazos["rendimientoPelton"] = (puntosPelton[:, 0], puntosPelton[:, 1])
resultados["rendimientoPelton"] = {"descripcion": "Rendimiento η*, Pelton de un inyector", "eje": "rendimiento", "unidad": "—",
                                   "nsMin": round(float(puntosPelton[:, 0].min()), 1), "nsMax": round(float(puntosPelton[:, 0].max()), 1),
                                   "puntos": int(len(puntosPelton)), "grado": None}

with open(f"{carpetaSalida}/curvasDigitalizadas.csv", "w", encoding="utf-8") as archivo:
    archivo.write("curva,descripcion,ns,valor,unidad\n")
    for fila in tablas:
        archivo.write(f"{fila[0]},\"{fila[1]}\",{fila[2]},{fila[3]},{fila[4]}\n")

json.dump({"calibracion": {"pxPorNs": ax, "pxNs0": bx, "pxPorRelacion": ay, "pxRelacion0": by,
                           "errorMaxCuadriculaXpx": round(float(errorCalibracionX), 2),
                           "errorMaxCuadriculaYpx": round(float(errorCalibracionY), 2)},
           "curvas": resultados}, open(f"{carpetaSalida}/ajustes.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

# --- Superposición para validar ---
superpuesta = imagen.copy()
dibujo = ImageDraw.Draw(superpuesta)
for nombre, (ns, rel) in trazos.items():
    dibujo.line([(nsAPx(n), relAPy(r)) for n, r in zip(ns, rel)], fill=(230, 0, 0), width=2)
superpuesta.resize((superpuesta.width * 2, superpuesta.height * 2)).save(f"{carpetaSalida}/superposicion.png")

print(f"calibración: error máximo en la cuadrícula {errorCalibracionX:.2f} px (x), {errorCalibracionY:.2f} px (y); "
      f"1 px = {1 / ax:.2f} ns y {-1 / ay:.4f} de relación")
for nombre, r in resultados.items():
    print(nombre, r["nsMin"], "-", r["nsMax"], "| puntos", r["puntos"], "| ajuste grado", r["grado"],
          "| error rms", r.get("errorRmsAjusteRelacion"), "máx", r.get("errorMaxAjusteRelacion"))
