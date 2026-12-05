"""Relaciones de diseño de turbinas en función de la velocidad específica (Agüera Soriano, 2001).

Curvas digitalizadas del gráfico de Agüera Soriano, J. (2001), «Mecánica de fluidos incompresibles y
turbomáquinas hidráulicas», según la sección 10 de docs/especificaciones/hidraulica/turbinas/
Diseno_turbinas.md (datos en datos/ajustesUnidadesReales.json). Fuente principal para la Kaplan.
Fuera del rango de cada curva se advierte en lugar de extrapolar en silencio.
"""
import numpy as np
import polars as pl


class CurvasDisenoAguera:
    """Valor de cada curva del gráfico para una velocidad específica ns = n·√Pe(CV)/H^1,25."""

    # Polinomios en x = ns/100 (coeficientes de mayor a menor grado), con su rango de ns y su unidad
    polinomios = {
        "alfa1Francis": ("Ángulo α1* del distribuidor, Francis", "°", 54.9, 445.8, (0.0581157, -1.33963, 9.97124, 4.92528)),
        "rendimientoFrancis": ("Rendimiento η*, Francis", "—", 63.9, 496.1, (-0.00055946, 0.00808693, -0.0479331, 0.120988, 0.841545)),
        "rendimientoHelice": ("Rendimiento η*, hélice/Kaplan", "—", 404.6, 894.2, (-0.000701909, 0.00969625, -0.0526759, 1.06125)),
        "alabesFrancis": ("Número de álabes z, Francis", "álabes", 54.9, 445.8, (-1.46597, 18.461)),
        "DtD1Francis": ("Dt/D1, Francis", "—", 62.1, 469.2, (0.00661744, -0.0798223, 0.44579, 0.410249)),
        "D2D1Francis": ("≈D2/D1, Francis", "—", 60.3, 445.8, (0.00206099, -0.0537459, 0.398725, 0.108323)),
        "U1Francis": ("U1* (coeficiente de velocidad periférica), Francis", "—", 54.9, 445.8, (0.00281638, -0.0312179, 0.129352, 0.615946)),
        "BD1Francis": ("B/D1, Francis", "—", 54.9, 444.1, (0.0113981, 0.105505, 0.01367)),
        "BDdFrancis": ("B/Dd, Francis", "—", 54.9, 445.8, (0.00237215, -0.03143, 0.187192, -0.0210305)),
    }
    # Hélice/Kaplan: rectas entre valores redondos de los extremos (ns 400 a 900): valor = ordenada + pendiente·ns
    rectasHelice = {
        "alabesHelice": ("Número de álabes z, hélice/Kaplan", "álabes", 400.0, 900.0, 9.4, -0.006),
        "BDHelice": ("B/D, hélice/Kaplan", "—", 400.0, 900.0, 0.328, 0.00008),
        "Ca2Helice": ("Coeficiente Ca², hélice/Kaplan", "—", 400.0, 900.0, 0.056, 0.00036),
    }
    # Pelton de un inyector: puntos digitalizados (ns, η*), aproximados; se interpolan
    puntosRendimientoPelton = (
        (11.9, 0.8459), (13.7, 0.8597), (15.5, 0.8626), (17.3, 0.8684), (19.1, 0.8727), (20.8, 0.8756),
        (22.6, 0.8793), (24.4, 0.8793), (26.2, 0.88), (28.0, 0.88), (29.8, 0.88), (31.6, 0.8793),
        (33.4, 0.8771), (35.2, 0.8727), (37.0, 0.8684),
    )
    rangoKaplan = (400.0, 900.0)
    relacionDiametrosKaplan = (0.4, 0.5)  # Di/D del gráfico, sin curva

    @classmethod
    def nombresCurvas(cls) -> list:
        return list(cls.polinomios) + list(cls.rectasHelice) + ["rendimientoPelton"]

    @classmethod
    def describir(cls, curva: str) -> dict:
        """{'descripcion', 'unidad', 'nsMinimo', 'nsMaximo'} de una curva."""
        if curva in cls.polinomios:
            descripcion, unidad, nsMin, nsMax, _ = cls.polinomios[curva]
        elif curva in cls.rectasHelice:
            descripcion, unidad, nsMin, nsMax, _, _ = cls.rectasHelice[curva]
        elif curva == "rendimientoPelton":
            descripcion, unidad = "Rendimiento η*, Pelton de un inyector (aproximado)", "—"
            nsMin, nsMax = cls.puntosRendimientoPelton[0][0], cls.puntosRendimientoPelton[-1][0]
        else:
            raise ValueError(f"Curva '{curva}' no válida. Opciones: {', '.join(cls.nombresCurvas())}.")
        return {"descripcion": descripcion, "unidad": unidad, "nsMinimo": nsMin, "nsMaximo": nsMax}

    @classmethod
    def evaluar(cls, curva: str, velocidadEspecifica):
        """Valor de la curva (escalar o arreglo) sin comprobar el rango."""
        ns = np.asarray(velocidadEspecifica, dtype=float)
        if curva in cls.polinomios:
            valor = np.polyval(cls.polinomios[curva][4], ns / 100)
        elif curva in cls.rectasHelice:
            _, _, _, _, ordenada, pendiente = cls.rectasHelice[curva]
            valor = ordenada + pendiente * ns
        elif curva == "rendimientoPelton":
            puntos = np.array(cls.puntosRendimientoPelton)
            valor = np.interp(ns, puntos[:, 0], puntos[:, 1])
        else:
            raise ValueError(f"Curva '{curva}' no válida. Opciones: {', '.join(cls.nombresCurvas())}.")
        return float(valor) if np.ndim(valor) == 0 else valor

    @classmethod
    def valor(cls, curva: str, velocidadEspecifica: float) -> dict:
        """{'valor', 'dentroRango', 'advertencia'}: fuera del rango se advierte en lugar de extrapolar en silencio."""
        info = cls.describir(curva)
        dentro = info["nsMinimo"] <= velocidadEspecifica <= info["nsMaximo"]
        advertencia = "" if dentro else (
            f"{info['descripcion']}: ns = {velocidadEspecifica:.1f} está fuera del rango digitalizado "
            f"({info['nsMinimo']:g} a {info['nsMaximo']:g}); el valor es una extrapolación."
        )
        return {"valor": cls.evaluar(curva, velocidadEspecifica), "dentroRango": dentro, "advertencia": advertencia}

    @classmethod
    def relacionesKaplan(cls, velocidadEspecifica: float) -> dict:
        """z (sin redondear y redondeado), B/D, Ca² y η* de la hélice/Kaplan, con advertencias de rango."""
        advertencias = []
        if not cls.rangoKaplan[0] <= velocidadEspecifica <= cls.rangoKaplan[1]:
            advertencias.append(
                f"ns = {velocidadEspecifica:.1f} está fuera del rango de la hélice/Kaplan en el gráfico (400 a 900)."
            )
        z = cls.evaluar("alabesHelice", velocidadEspecifica)
        return {
            "numeroAlabesContinuo": z,
            "numeroAlabes": max(1, int(np.floor(z + 0.5))),
            "relacionAnchoDiametro": cls.evaluar("BDHelice", velocidadEspecifica),
            "coeficienteDescarga2": cls.evaluar("Ca2Helice", velocidadEspecifica),
            "rendimiento": cls.evaluar("rendimientoHelice", velocidadEspecifica),
            "advertencias": advertencias,
        }

    @classmethod
    def relacionesFrancis(cls, velocidadEspecifica: float) -> pl.DataFrame:
        """Todas las relaciones de la Francis en ns, con su rango y advertencia (informativo)."""
        filas = []
        for curva in ("rendimientoFrancis", "alfa1Francis", "alabesFrancis", "DtD1Francis", "D2D1Francis", "U1Francis", "BD1Francis", "BDdFrancis"):
            info, resultado = cls.describir(curva), cls.valor(curva, velocidadEspecifica)
            filas.append({"Curva": curva, "Descripcion": info["descripcion"], "Valor": resultado["valor"], "Unidad": info["unidad"],
                          "DentroRango": resultado["dentroRango"]})
        return pl.DataFrame(filas)

    @classmethod
    def tablaCurva(cls, curva: str, paso: float = 5.0) -> pl.DataFrame:
        """Curva muestreada en su rango, para graficarla."""
        info = cls.describir(curva)
        ns = np.unique(np.concatenate([np.arange(info["nsMinimo"], info["nsMaximo"], paso), [info["nsMaximo"]]]))
        return pl.DataFrame({"ns": ns, "valor": np.asarray(cls.evaluar(curva, ns), dtype=float)})
