import tempfile
from pathlib import Path

import polars as pl
import streamlit as st

from energias.comun.graficadorRecursoCinetico import GraficadorRecursoCinetico
from energias.comun.recursoCinetico import LIMITE_BETZ, TurbinaCinetica
from energias.mar.corrientes import AnalisisCorrientes, LectorCopernicus

# interfaz/pages/6_CorrientesMarinas.py -> raíz del repositorio
carpetaRaiz = Path(__file__).resolve().parents[2]
carpetaData = carpetaRaiz / "data" / "mar"
carpetaOutputs = carpetaRaiz / "outputs" / "mar"
formatos = ("png", "svg")


@st.cache_resource(show_spinner="Leyendo el NetCDF de Copernicus...")
def leerPunto(rutas: tuple, latitud: float, longitud: float, profundidadEje: float) -> tuple:
    return LectorCopernicus([Path(r) for r in rutas]).leer(latitud, longitud, profundidadEje)


@st.cache_resource(show_spinner="Calculando el recurso de corrientes...")
def analizar(rutas: tuple, latitud: float, longitud: float, profundidadEje: float, turbina: dict, densidad: float, filtroIqr: bool) -> tuple:
    _, serie = leerPunto(rutas, latitud, longitud, profundidadEje)
    objetoTurbina = TurbinaCinetica(**turbina)
    return objetoTurbina, AnalisisCorrientes(serie, objetoTurbina, densidad, filtroIqr).calcular()


@st.cache_data(show_spinner="Generando las gráficas...")
def figuras(rutas: tuple, latitud: float, longitud: float, profundidadEje: float, turbina: dict, densidad: float, filtroIqr: bool) -> dict:
    objetoTurbina, resultados = analizar(rutas, latitud, longitud, profundidadEje, turbina, densidad, filtroIqr)
    graficador = GraficadorRecursoCinetico()
    return {
        nombre: {formato: graficador.figuraABytes(fig, formato) for formato in formatos}
        for nombre, fig in graficador.figurasResultados(resultados, objetoTurbina, "agua").items()
    }


class InterfazCorrientes:
    """Página de las corrientes marinas: recurso en un punto (Copernicus Marine) y energía de una turbina de corriente.

    Las claves de st.session_state llevan el prefijo de la tecnología ('corrientes_').
    """

    prefijoEstado = "corrientes_"

    @classmethod
    def clave(cls, nombre: str) -> str:
        return f"{cls.prefijoEstado}{nombre}"

    # ------------------------------------------------------------------
    # Entradas
    # ------------------------------------------------------------------
    def elegirArchivos(self, barra) -> tuple:
        origen = barra.radio("NetCDF de Copernicus Marine", ["Carpeta data/mar", "Subir archivos"], horizontal=True, key=self.clave("origen"))
        if origen.startswith("Carpeta"):
            archivos = sorted(archivo.name for archivo in carpetaData.glob("*.nc"))
            if not archivos:
                barra.warning("No hay archivos .nc en data/mar.")
                return ()
            elegidos = barra.multiselect("Archivos (del mismo producto)", archivos, default=archivos[:1], key=self.clave("archivos"))
            return tuple(str(carpetaData / nombre) for nombre in elegidos)
        subidos = barra.file_uploader("NetCDF (.nc) con uo y vo", type=["nc"], accept_multiple_files=True, key=self.clave("subidos"))
        rutas = []
        for archivo in subidos or []:
            ruta = Path(tempfile.gettempdir()) / f"plataformaEnergias_{archivo.file_id}.nc"
            if not ruta.exists():
                ruta.write_bytes(archivo.getvalue())
            rutas.append(str(ruta))
        return tuple(rutas)

    def mostrarBarraLateral(self):
        barra = st.sidebar
        barra.title("Parámetros de las corrientes")

        barra.subheader("Datos y punto")
        rutas = self.elegirArchivos(barra)
        latitud = barra.number_input("Latitud (°)", min_value=-90.0, max_value=90.0, value=20.5553, step=0.01, format="%.4f", key=self.clave("latitud"))
        longitud = barra.number_input("Longitud (°, negativa al oeste)", min_value=-180.0, max_value=360.0, value=-86.9290, step=0.01, format="%.4f", key=self.clave("longitud"))
        profundidad = barra.number_input("Profundidad del eje (m)", min_value=0.1, value=13.5, step=0.5, key=self.clave("profundidad"))
        densidad = barra.number_input("Densidad del agua (kg/m³)", min_value=990.0, max_value=1050.0, value=AnalisisCorrientes.densidadPorDefecto, step=0.1, key=self.clave("densidad"))
        filtroIqr = barra.checkbox("Filtrar atípicos (IQR)", value=False, key=self.clave("filtroIqr"),
                                   help="Desactivado por defecto: en un reanálisis los extremos son físicos.")

        barra.subheader("Turbina")
        barra.caption("Valores del piloto de Cozumel (Alcérreca-Huerta et al., 2019).")
        diametro = barra.number_input("Diámetro del rotor (m)", min_value=0.1, value=3.0, step=0.5, key=self.clave("diametro"))
        velocidadArranque = barra.number_input("Velocidad de arranque (m/s)", min_value=0.01, value=0.69, step=0.01, key=self.clave("arranque"))
        velocidadNominal = barra.number_input("Velocidad nominal (m/s)", min_value=0.02, value=1.5, step=0.1, key=self.clave("nominal"))
        conCorte = barra.checkbox("Velocidad de corte", value=False, key=self.clave("conCorte"))
        velocidadCorte = None
        if conCorte:
            velocidadCorte = float(barra.number_input("Velocidad de corte (m/s)", min_value=0.05, value=3.0, step=0.1, key=self.clave("corte")))
        usarBetz = barra.checkbox("Cp = 16/27 (límite de Betz)", value=False, key=self.clave("betz"))
        coeficientePotencia = LIMITE_BETZ
        if not usarBetz:
            coeficientePotencia = barra.number_input("Coeficiente de potencia Cp", min_value=0.05, max_value=0.59, value=0.35, step=0.01, key=self.clave("cp"))
        disponibilidad = barra.number_input("Disponibilidad", min_value=0.01, max_value=1.0, value=0.85, step=0.01, key=self.clave("disponibilidad"))

        if not rutas:
            return None
        return {
            "rutas": rutas, "latitud": float(latitud), "longitud": float(longitud), "profundidadEje": float(profundidad),
            "turbina": {
                "diametro": float(diametro), "velocidadArranque": float(velocidadArranque), "velocidadNominal": float(velocidadNominal),
                "velocidadCorte": velocidadCorte, "coeficientePotencia": float(coeficientePotencia), "disponibilidad": float(disponibilidad),
            },
            "densidad": float(densidad), "filtroIqr": filtroIqr,
        }

    # ------------------------------------------------------------------
    # Cálculo
    # ------------------------------------------------------------------
    def calcular(self, entradas: dict):
        try:
            metadatos, _ = leerPunto(entradas["rutas"], entradas["latitud"], entradas["longitud"], entradas["profundidadEje"])
            turbina, resultados = analizar(**entradas)
        except (ValueError, FileNotFoundError, OSError) as error:
            st.session_state.pop(self.clave("resultados"), None)
            st.error(f"No se pudo calcular el recurso de corrientes: {error}")
            return None
        estado = {"entradas": entradas, "metadatos": metadatos, "turbina": turbina, "resultados": resultados}
        st.session_state[self.clave("resultados")] = estado
        return estado

    # ------------------------------------------------------------------
    # Salidas
    # ------------------------------------------------------------------
    def mostrarFigura(self, bytesFigura: dict, nombre: str) -> None:
        st.image(bytesFigura["png"])
        columnaPng, columnaSvg, _ = st.columns([1, 1, 4])
        columnaPng.download_button("Descargar PNG", bytesFigura["png"], f"{nombre}.png", "image/png", key=self.clave(f"png_{nombre}"))
        columnaSvg.download_button("Descargar SVG", bytesFigura["svg"], f"{nombre}.svg", "image/svg+xml", key=self.clave(f"svg_{nombre}"))

    def mostrarTabla(self, df: pl.DataFrame, nombreArchivo: str) -> None:
        st.dataframe(df, hide_index=True)
        st.download_button("Descargar CSV", df.write_csv().encode("utf-8"), nombreArchivo, "text/csv", key=self.clave(f"csv_{nombreArchivo}"))

    def mostrarMetricas(self, estado: dict) -> None:
        m, r = estado["metadatos"], estado["resultados"]
        e, w, en = r["estadisticos"], r["weibull"], r["energia"]
        serie = r["serie"]
        st.caption(
            f"{m['descripcionProducto']} · celda ({m['celda'][0]:.4f}; {m['celda'][1]:.4f}) a {m['distanciaCelda_grados']:.3f}° "
            f"({m['distanciaCelda_km']:.1f} km) · nivel {m['profundidadNivel']:.2f} m · {serie.height:,} días "
            f"({serie['Fecha'].min():%Y-%m-%d} a {serie['Fecha'].max():%Y-%m-%d})"
        )
        columnas = st.columns(6)
        columnas[0].metric("Velocidad media (m/s)", f"{e['velocidadMedia']:.3f}")
        columnas[1].metric("Weibull k / c (m/s)", f"{w['forma']:.2f} / {w['escala']:.3f}")
        columnas[2].metric("Densidad de potencia (W/m²)", f"{e['densidadPotenciaReal']:,.0f}")
        columnas[3].metric("Energía (MWh/año)", f"{en['energia_Wh'] / 1e6:,.3f}")
        columnas[4].metric("Factor de planta", f"{en['factorPlanta']:.1%}")
        columnas[5].metric("Dirección media hacia", f"{r['direccionMediaHacia']:.1f}°")
        for advertencia in m["advertencias"] + r["advertencias"]:
            st.warning(advertencia)

    def mostrarRecurso(self, estado: dict, bytesFiguras: dict) -> None:
        r = estado["resultados"]
        e, w = r["estadisticos"], r["weibull"]
        st.subheader("Serie histórica")
        self.mostrarFigura(bytesFiguras["serie"], "serieCorriente")
        st.subheader("Climatología mensual")
        self.mostrarFigura(bytesFiguras["climatologia"], "climatologiaCorriente")
        self.mostrarTabla(r["climatologia"], "climatologiaMensual.csv")
        st.subheader("Estadísticos")
        tabla = pl.DataFrame({
            "Magnitud": ["Velocidad media", "Desviación estándar", "Percentil 10", "Mediana", "Percentil 90", "Velocidad máxima",
                         "Densidad de potencia teórica", "Densidad de potencia real", "Factor de energía", "Velocidad cúbica media",
                         "Densidad de potencia (Weibull)", "Densidad de potencia (Rayleigh)", "Weibull k", "Weibull c (con la media)",
                         "Weibull c (máxima verosimilitud)", "Estadístico KS"],
            "Valor": [e["velocidadMedia"], e["desviacionEstandar"], e["percentil10"], e["mediana"], e["percentil90"], e["velocidadMaxima"],
                      e["densidadPotenciaTeorica"], e["densidadPotenciaReal"], e["factorEnergia"], e["velocidadCubica"],
                      e["densidadPotenciaWeibull"], e["densidadPotenciaRayleigh"], w["forma"], w["escala"], w["escalaMaximaVerosimilitud"],
                      w["estadisticoKs"]],
            "Unidad": ["m/s", "m/s", "m/s", "m/s", "m/s", "m/s", "W/m²", "W/m²", "—", "m/s", "W/m²", "W/m²", "—", "m/s", "m/s", "—"],
        })
        self.mostrarTabla(tabla, "estadisticosCorriente.csv")
        st.subheader("Distribución de la velocidad")
        self.mostrarFigura(bytesFiguras["histograma"], "histogramaCorriente")
        st.subheader("Rosa de corrientes")
        self.mostrarFigura(bytesFiguras["rosa"], "rosaCorriente")
        self.mostrarTabla(r["rosa"], "rosaCorrientes.csv")

    def mostrarEnergia(self, estado: dict, bytesFiguras: dict) -> None:
        r, turbina = estado["resultados"], estado["turbina"]
        en, d = r["energia"], r["discretizacion"]
        st.markdown(
            f"**Turbina:** P_nom = {en['potenciaNominal_W'] / 1e3:.3f} kW · E = {en['energia_Wh'] / 1e6:,.3f} MWh/año · "
            f"FP = {en['factorPlanta']:.1%} · energía por área del rotor {en['energiaPorArea_kWhm2']:,.0f} kWh/m²·año."
        )
        st.markdown(
            f"**Validación cruzada:** con la serie, E = {r['energiaSerie_Wh'] / 1e6:,.3f} MWh/año ({r['diferenciaValidacion']:+.2%}). "
            f"**Discretización:** Δv = {d['ancho']:.4f} m/s, {len(d['velocidades'])} puntos hasta {d['velocidadMaxima']:.3f} m/s, Σp = {d['suma']:.6f}."
        )
        self.mostrarFigura(bytesFiguras["energiaIntervalos"], "energiaIntervalosCorriente")
        tabla = pl.DataFrame({
            "Velocidad_ms": d["velocidades"], "Probabilidad": d["probabilidades"],
            "Potencia_kW": turbina.potencia(d["velocidades"], r["estadisticos"]["densidad"]) / 1e3,
            "Energia_MWh": turbina.disponibilidad * 8760 * en["aportes_W"] / 1e6,
        })
        with st.expander("Discretización y curva de potencia (datos)"):
            self.mostrarTabla(tabla, "discretizacionCorriente.csv")
        if st.button("Guardar resultados en la carpeta outputs", key=self.clave("guardar")):
            carpetaOutputs.mkdir(parents=True, exist_ok=True)
            r["serie"].write_csv(carpetaOutputs / "serieCorriente.csv")
            r["climatologia"].write_csv(carpetaOutputs / "climatologiaMensual.csv")
            r["rosa"].write_csv(carpetaOutputs / "rosaCorrientes.csv")
            tabla.write_csv(carpetaOutputs / "discretizacionCorriente.csv")
            for nombre, bytesFigura in bytesFiguras.items():
                for formato, contenido in bytesFigura.items():
                    (carpetaOutputs / f"{nombre}Corriente.{formato}").write_bytes(contenido)
            st.success(f"Resultados guardados en {carpetaOutputs} (se sobrescriben los anteriores).")

    def mostrarFormulas(self) -> None:
        st.markdown("**Velocidad y dirección (hacia la que fluye)**")
        st.latex(r"v = \sqrt{u_o^2 + v_o^2} \qquad \theta = \operatorname{atan2}(u_o, v_o) \qquad \bar\theta = \operatorname{atan2}(\overline{u_o}, \overline{v_o})")
        st.markdown("**Densidad de potencia, Weibull y energía** (como en la eólica, con la densidad del agua de mar)")
        st.latex(r"P_{teo}/A = \tfrac12\,\rho\,\bar v^3 \qquad P_{real}/A = \tfrac12\,\rho\,\overline{v^3} \qquad c = \frac{\bar v}{\Gamma(1+1/k)}")
        st.latex(r"P(v) = \min\!\left(\tfrac12\,\rho\,A\,C_p\,v^3,\ \tfrac12\,\rho\,A\,C_p\,v_{nom}^3\right),\ v \ge v_{arr} \qquad E = D\cdot 8760 \sum_i P(v_i)\,p_i")

    def mostrarSupuestos(self, estado: dict) -> None:
        texto = [
            "- Producto de Copernicus identificado por el atributo subset:datasetId; no se mezclan reanálisis y análisis-pronóstico, "
            "y del análisis-pronóstico se descartan las fechas posteriores a la descarga.",
            "- Se usa el nivel más cercano a la profundidad del eje y la celda con agua más cercana al punto (aviso si está a más de 1,5 celdas).",
            "- Sin filtro IQR por defecto; densidad del agua constante.",
            "- Curva de potencia genérica con Cp constante; disponibilidad constante.",
        ]
        texto += [f"- {limitacion}" for limitacion in estado["resultados"]["limitaciones"]]
        st.markdown("\n".join(texto))

    def ejecutar(self) -> None:
        st.set_page_config(page_title="Corrientes marinas", layout="wide")
        st.title("Corrientes marinas: recurso y turbina de corriente")
        entradas = self.mostrarBarraLateral()
        if entradas is None:
            st.info("Elige o sube uno o más NetCDF de Copernicus Marine en la barra lateral.")
            return
        estado = self.calcular(entradas)
        if estado is None:
            return
        self.mostrarMetricas(estado)
        bytesFiguras = figuras(**entradas)
        pestanas = st.tabs(["Recurso", "Energía", "Fórmulas", "Supuestos"])
        with pestanas[0]:
            self.mostrarRecurso(estado, bytesFiguras)
        with pestanas[1]:
            self.mostrarEnergia(estado, bytesFiguras)
        with pestanas[2]:
            self.mostrarFormulas()
        with pestanas[3]:
            self.mostrarSupuestos(estado)


InterfazCorrientes().ejecutar()
