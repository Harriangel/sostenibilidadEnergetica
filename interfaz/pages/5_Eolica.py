import tempfile
from pathlib import Path

import polars as pl
import streamlit as st

from energias.comun.graficadorRecursoCinetico import GraficadorRecursoCinetico
from energias.comun.recursoCinetico import LIMITE_BETZ, TurbinaCinetica
from energias.eolica.analisisEolico import AnalisisEolico
from energias.eolica.estela import DisposicionParque
from energias.eolica.lectorViento import LectorEstacion, LectorNasaPower

# interfaz/pages/5_Eolica.py -> raíz del repositorio
carpetaRaiz = Path(__file__).resolve().parents[2]
carpetaData = carpetaRaiz / "data" / "eolica"
carpetaOutputs = carpetaRaiz / "outputs" / "eolica"
formatos = ("png", "svg")


def esNasaPower(ruta: str) -> bool:
    with open(ruta, encoding="utf-8-sig", errors="replace") as archivo:
        return archivo.readline().strip().startswith("-BEGIN HEADER-")


@st.cache_resource(show_spinner="Leyendo la serie de viento...")
def leerSerie(ruta: str) -> tuple:
    lector = LectorNasaPower(Path(ruta)) if esNasaPower(ruta) else LectorEstacion(Path(ruta))
    return lector.leer()


@st.cache_resource(show_spinner="Calculando el recurso eólico...")
def analizar(ruta: str, alturaMedicion: float, turbina: dict, sitio: dict, parque: dict) -> tuple:
    _, serie = leerSerie(ruta)
    objetoTurbina = TurbinaCinetica(**turbina)
    analisis = AnalisisEolico(serie, alturaMedicion, objetoTurbina, **sitio)
    return objetoTurbina, analisis.calcular(analisis.disposicionesEstandar(**parque))


@st.cache_data(show_spinner="Generando las gráficas...")
def figuras(ruta: str, alturaMedicion: float, turbina: dict, sitio: dict, parque: dict) -> dict:
    """{nombre: {formato: bytes}}."""
    objetoTurbina, resultados = analizar(ruta, alturaMedicion, turbina, sitio, parque)
    graficador = GraficadorRecursoCinetico()
    return {
        nombre: {formato: graficador.figuraABytes(fig, formato) for formato in formatos}
        for nombre, fig in graficador.figurasResultados(resultados, objetoTurbina, "viento").items()
    }


class InterfazEolica:
    """Página de la eólica en tierra: recurso, energía de una turbina y parque con estela de Jensen.

    El cálculo se rehace en cada cambio de las entradas; la serie, los resultados y las gráficas se guardan en caché.
    Las claves de st.session_state llevan el prefijo de la tecnología ('eolica_').
    """

    prefijoEstado = "eolica_"

    @classmethod
    def clave(cls, nombre: str) -> str:
        return f"{cls.prefijoEstado}{nombre}"

    # ------------------------------------------------------------------
    # Entradas
    # ------------------------------------------------------------------
    def elegirArchivo(self, barra):
        origen = barra.radio("Serie de viento", ["Carpeta data/eolica", "Subir archivo"], horizontal=True, key=self.clave("origen"))
        if origen.startswith("Carpeta"):
            archivos = sorted(archivo.name for archivo in carpetaData.glob("*.csv"))
            if not archivos:
                barra.warning("No hay archivos .csv en data/eolica.")
                return None
            return str(carpetaData / barra.selectbox("Archivo", archivos, key=self.clave("archivo")))
        barra.caption("NASA POWER horario (.csv) o estación con columnas FechaHora, Velocidad, Direccion y opcionales Presion (kPa) y Temperatura (°C).")
        archivoSubido = barra.file_uploader("Serie (.csv)", type=["csv"], key=self.clave("subido"))
        if archivoSubido is None:
            return None
        ruta = Path(tempfile.gettempdir()) / f"plataformaEnergias_{archivoSubido.file_id}.csv"
        if not ruta.exists():
            ruta.write_bytes(archivoSubido.getvalue())
        return str(ruta)

    def mostrarBarraLateral(self):
        barra = st.sidebar
        barra.title("Parámetros de la eólica")

        barra.subheader("Datos")
        ruta = self.elegirArchivo(barra)
        if ruta is None:
            return None
        try:
            metadatos, _ = leerSerie(ruta)
        except (ValueError, FileNotFoundError) as error:
            st.error(f"No se pudo leer la serie: {error}")
            return None
        alturaArchivo = metadatos.get("alturaMedicion")
        alturaMedicion = barra.number_input(
            "Altura de medición (m)", min_value=0.5, value=float(alturaArchivo or 10.0), step=1.0,
            key=self.clave(f"alturaMedicion_{alturaArchivo}"), help="NASA POWER la indica en el nombre de la columna (WS50M → 50 m).",
        )

        barra.subheader("Sitio")
        alturaBuje = barra.number_input("Altura del buje (m)", min_value=1.0, value=100.0, step=5.0, key=self.clave("alturaBuje"))
        terrenos = list(AnalisisEolico.rugosidades) + ["Otro valor"]
        terreno = barra.selectbox("Terreno (rugosidad z₀)", terrenos, index=terrenos.index("Pocos árboles"), key=self.clave("terreno"))
        if terreno == "Otro valor":
            rugosidad = barra.number_input("z₀ (m)", min_value=0.00001, value=0.1, step=0.01, format="%.5f", key=self.clave("rugosidad"))
        else:
            rugosidad = AnalisisEolico.rugosidades[terreno]
            barra.caption(f"z₀ = {rugosidad:g} m")
        filtroIqr = barra.checkbox("Filtrar atípicos (IQR)", value=True, key=self.clave("filtroIqr"))
        barra.caption("Si la serie no trae presión y temperatura, la densidad se calcula con estos valores fijos:")
        presion = barra.number_input("Presión (kPa)", min_value=50.0, max_value=110.0, value=101.325, step=0.1, format="%.3f", key=self.clave("presion"))
        temperatura = barra.number_input("Temperatura (°C)", min_value=-40.0, max_value=50.0, value=15.0, step=1.0, key=self.clave("temperatura"))

        barra.subheader("Turbina")
        diametro = barra.number_input("Diámetro del rotor (m)", min_value=1.0, value=82.3, step=1.0, key=self.clave("diametro"))
        potenciaNominal = barra.number_input("Potencia nominal (MW)", min_value=0.001, value=1.5, step=0.1, format="%.3f", key=self.clave("potenciaNominal"))
        velocidadArranque = barra.number_input("Velocidad de arranque (m/s)", min_value=0.1, value=3.0, step=0.5, key=self.clave("arranque"))
        velocidadCorte = barra.number_input("Velocidad de corte (m/s)", min_value=1.0, value=22.0, step=1.0, key=self.clave("corte"))
        usarBetz = barra.checkbox("Cp = 16/27 (límite de Betz)", value=False, key=self.clave("betz"))
        coeficientePotencia = LIMITE_BETZ
        if not usarBetz:
            coeficientePotencia = barra.number_input("Coeficiente de potencia Cp", min_value=0.05, max_value=0.59, value=0.45, step=0.01, key=self.clave("cp"))
        coeficienteEmpuje = barra.number_input("Coeficiente de empuje CT (estela)", min_value=0.1, max_value=0.99, value=0.88, step=0.01, key=self.clave("ct"))
        disponibilidad = barra.number_input("Disponibilidad", min_value=0.01, max_value=1.0, value=1.0, step=0.01, key=self.clave("disponibilidad"))

        barra.subheader("Parque")
        filas = barra.number_input("Filas", min_value=1, value=2, step=1, key=self.clave("filas"))
        porFila = barra.number_input("Turbinas por fila", min_value=1, value=2, step=1, key=self.clave("porFila"))
        separacionL = barra.number_input("Separación entre filas (D)", min_value=1.0, value=5.0, step=0.5, key=self.clave("separacionL"))
        separacionT = barra.number_input("Separación en la fila (D)", min_value=1.0, value=3.0, step=0.5, key=self.clave("separacionT"))

        return {
            "ruta": ruta,
            "alturaMedicion": float(alturaMedicion),
            "turbina": {
                "diametro": float(diametro), "velocidadArranque": float(velocidadArranque), "potenciaNominal": float(potenciaNominal) * 1e6,
                "velocidadCorte": float(velocidadCorte), "coeficientePotencia": float(coeficientePotencia),
                "coeficienteEmpuje": float(coeficienteEmpuje), "disponibilidad": float(disponibilidad),
            },
            "sitio": {
                "alturaBuje": float(alturaBuje), "rugosidad": float(rugosidad), "filtroIqr": filtroIqr,
                "presionFija_kPa": float(presion), "temperaturaFija_C": float(temperatura),
            },
            "parque": {"filas": int(filas), "porFila": int(porFila), "separacionLongitudinalD": float(separacionL), "separacionTransversalD": float(separacionT)},
        }

    # ------------------------------------------------------------------
    # Cálculo
    # ------------------------------------------------------------------
    def calcular(self, entradas: dict):
        try:
            turbina, resultados = analizar(**entradas)
        except (ValueError, FileNotFoundError) as error:
            st.session_state.pop(self.clave("resultados"), None)
            st.error(f"No se pudo calcular el recurso eólico: {error}")
            return None
        estado = {"entradas": entradas, "turbina": turbina, "resultados": resultados, "metadatos": leerSerie(entradas["ruta"])[0]}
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
        r = estado["resultados"]
        e, w, en = r["estadisticos"], r["weibull"], r["energia"]
        metadatos = estado["metadatos"]
        ubicacion = f" · lat {metadatos['latitud']}°, lon {metadatos['longitud']}°" if "latitud" in metadatos else ""
        st.caption(
            f"{Path(estado['entradas']['ruta']).name}{ubicacion} · {r['registrosLeidos']:,} registros, {r['filtro']['eliminados']} eliminados por IQR · "
            f"extrapolación de {estado['entradas']['alturaMedicion']:g} a {estado['entradas']['sitio']['alturaBuje']:g} m (factor {r['factorExtrapolacion']:.4f})"
        )
        columnas = st.columns(6)
        columnas[0].metric("Velocidad media en el buje (m/s)", f"{e['velocidadMedia']:.2f}")
        columnas[1].metric("Weibull k / c (m/s)", f"{w['forma']:.2f} / {w['escala']:.2f}")
        columnas[2].metric("Densidad de potencia (W/m²)", f"{e['densidadPotenciaReal']:,.0f}")
        columnas[3].metric("Energía por turbina (MWh/año)", f"{en['energia_Wh'] / 1e6:,.1f}")
        columnas[4].metric("Factor de planta", f"{en['factorPlanta']:.1%}")
        if "direccionPredominante" in r:
            columnas[5].metric("Dirección predominante", f"{r['direccionPredominante']['direccion']:g}°")
        for advertencia in r["advertencias"]:
            st.warning(advertencia)

    def mostrarRecurso(self, estado: dict, bytesFiguras: dict) -> None:
        r = estado["resultados"]
        e, w = r["estadisticos"], r["weibull"]
        st.subheader("Serie a la altura del buje")
        self.mostrarFigura(bytesFiguras["serie"], "serie")
        st.subheader("Estadísticos")
        tabla = pl.DataFrame({
            "Magnitud": ["Velocidad media", "Desviación estándar", "Intensidad de turbulencia", "Percentil 10", "Mediana", "Percentil 90",
                         "Velocidad máxima", "Densidad del aire", "Densidad de potencia teórica", "Densidad de potencia real",
                         "Factor de energía", "Velocidad cúbica media", "Densidad de potencia (Weibull)", "Densidad de potencia (Rayleigh)",
                         "Weibull k", "Weibull c (con la media)", "Weibull c (máxima verosimilitud)", "Estadístico KS"],
            "Valor": [e["velocidadMedia"], e["desviacionEstandar"], e["intensidadTurbulencia"], e["percentil10"], e["mediana"], e["percentil90"],
                      e["velocidadMaxima"], e["densidad"], e["densidadPotenciaTeorica"], e["densidadPotenciaReal"], e["factorEnergia"],
                      e["velocidadCubica"], e["densidadPotenciaWeibull"], e["densidadPotenciaRayleigh"], w["forma"], w["escala"],
                      w["escalaMaximaVerosimilitud"], w["estadisticoKs"]],
            "Unidad": ["m/s", "m/s", "—", "m/s", "m/s", "m/s", "m/s", "kg/m³", "W/m²", "W/m²", "—", "m/s", "W/m²", "W/m²", "—", "m/s", "m/s", "—"],
        })
        self.mostrarTabla(tabla, "estadisticosViento.csv")
        st.subheader("Distribución de la velocidad")
        self.mostrarFigura(bytesFiguras["histograma"], "histograma")
        if "rosa" in r:
            st.subheader("Rosa de vientos")
            self.mostrarFigura(bytesFiguras["rosa"], "rosa")
            self.mostrarTabla(r["rosa"], "rosaVientos.csv")
        st.subheader("Perfil horario medio")
        self.mostrarFigura(bytesFiguras["perfilHorarioVelocidad"], "perfilHorarioVelocidad")
        self.mostrarFigura(bytesFiguras["perfilHorarioPotencia"], "perfilHorarioPotencia")

    def mostrarEnergia(self, estado: dict, bytesFiguras: dict) -> None:
        r, turbina = estado["resultados"], estado["turbina"]
        en, d = r["energia"], r["discretizacion"]
        st.markdown(
            f"**Turbina:** P_nom = {en['potenciaNominal_W'] / 1e6:.3f} MW · E = {en['energia_Wh'] / 1e6:,.1f} MWh/año · "
            f"FP = {en['factorPlanta']:.1%} · potencia media {en['potenciaMedia_W'] / 1e3:,.0f} kW."
        )
        st.markdown(
            f"**Validación cruzada:** con la serie, E = {r['energiaSerie_Wh'] / 1e6:,.1f} MWh/año ({r['diferenciaValidacion']:+.2%}). "
            f"**Discretización:** Δv = {d['ancho']:.4f} m/s, {len(d['velocidades'])} puntos hasta {d['velocidadMaxima']:.2f} m/s, Σp = {d['suma']:.6f}."
        )
        self.mostrarFigura(bytesFiguras["energiaIntervalos"], "energiaIntervalos")
        tabla = pl.DataFrame({
            "Velocidad_ms": d["velocidades"], "Probabilidad": d["probabilidades"],
            "Potencia_kW": turbina.potencia(d["velocidades"], r["estadisticos"]["densidad"]) / 1e3,
            "Energia_MWh": turbina.disponibilidad * 8760 * en["aportes_W"] / 1e6,
        })
        with st.expander("Discretización y curva de potencia (datos)"):
            self.mostrarTabla(tabla, "discretizacion.csv")

    def mostrarParque(self, estado: dict, bytesFiguras: dict) -> None:
        r, turbina = estado["resultados"], estado["turbina"]
        parque = estado["entradas"]["parque"]
        for advertencia in DisposicionParque.advertenciasSeparacion(
            parque["separacionLongitudinalD"] * turbina.diametro, parque["separacionTransversalD"] * turbina.diametro, turbina.diametro
        ):
            st.warning(advertencia)
        st.caption(
            f"Estela de Jensen con k_w = {r['constanteDecaimiento']:.4f}; el viento llega desde la dirección predominante, "
            "a lo largo de las filas (caso más desfavorable de un solo sector)."
        )
        resumen = pl.DataFrame({
            "Disposición": list(r["parques"]),
            "Energia_MWh": [p["energiaParque_Wh"] / 1e6 for p in r["parques"].values()],
            "FactorPlanta": [p["factorPlanta"] for p in r["parques"].values()],
            "PerdidasEstela": [p["perdidasEstela"] for p in r["parques"].values()],
        })
        self.mostrarTabla(resumen, "parques.csv")
        for nombre, datos in r["parques"].items():
            st.subheader(f"Disposición en {nombre}")
            self.mostrarFigura(bytesFiguras[f"disposicion_{nombre}"], f"disposicion_{nombre}")
            self.mostrarTabla(datos["tabla"], f"parque_{nombre}.csv")

    def guardar(self, estado: dict, bytesFiguras: dict) -> None:
        if st.button("Guardar resultados en la carpeta outputs", key=self.clave("guardar")):
            r = estado["resultados"]
            carpetaOutputs.mkdir(parents=True, exist_ok=True)
            r["perfilHorario"].write_csv(carpetaOutputs / "perfilHorario.csv")
            if "rosa" in r:
                r["rosa"].write_csv(carpetaOutputs / "rosaVientos.csv")
            for nombre, datos in r["parques"].items():
                datos["tabla"].write_csv(carpetaOutputs / f"parque_{nombre}.csv")
            for nombre, bytesFigura in bytesFiguras.items():
                for formato, contenido in bytesFigura.items():
                    (carpetaOutputs / f"{nombre}.{formato}").write_bytes(contenido)
            st.success(f"Resultados guardados en {carpetaOutputs} (se sobrescriben los anteriores).")

    def mostrarFormulas(self) -> None:
        st.markdown("**Preprocesamiento**")
        st.latex(r"\rho = \frac{1000\,P}{R\,(T + 273{,}15)},\ R = 287{,}05 \qquad v_h = v_{med}\,\frac{\ln(z_h/z_0)}{\ln(z_{med}/z_0)}")
        st.markdown("**Estadísticos y densidad de potencia**")
        st.latex(r"P_{teo}/A = \tfrac12\,\bar\rho\,\bar v^3 \qquad P_{real}/A = \tfrac12\,\overline{\rho\,v^3} \qquad F_e = \frac{P_{real}}{P_{teo}} \qquad v_{cub} = \bar v\,F_e^{1/3}")
        st.markdown("**Weibull (máxima verosimilitud para k; c con la media)**")
        st.latex(r"\frac{\sum v^k \ln v}{\sum v^k} - \frac1k - \overline{\ln v} = 0 \qquad c = \frac{\bar v}{\Gamma(1 + 1/k)}")
        st.markdown("**Curva de potencia y energía**")
        st.latex(r"P(v) = \min\!\left(\tfrac12\,\rho\,A\,C_p\,v^3,\ P_{nom}\right),\ v_{arr} \le v < v_{corte} \qquad E = D\cdot 8760 \sum_i P(v_i)\,p_i")
        st.markdown("**Estela de Jensen**")
        st.latex(r"k_w = \frac{0{,}5}{\ln(z_h/z_0)} \qquad \delta = \frac{1 - \sqrt{1 - C_T}}{(1 + 2 k_w x / D)^2} \qquad \delta_j = \sqrt{\sum_i (\delta_{ij}\,f_{ij})^2}")

    def mostrarSupuestos(self) -> None:
        st.markdown(
            "- Datos horarios (los de menor resolución se promedian por hora; la dirección con media vectorial).\n"
            "- Perfil logarítmico neutro para extrapolar al buje; la densidad no se corrige con la altura (baja ~1 % a 100 m).\n"
            "- Sin presión y temperatura en la serie, densidad constante con los valores fijos de la barra lateral.\n"
            "- El factor de energía mezcla la densidad horaria y la representativa, como en la metodología.\n"
            "- Curva de potencia genérica con Cp constante (sin datos de fabricante); disponibilidad constante.\n"
            "- Discretización con Δv = 5 % de la media hasta el percentil 99,999 de la Weibull.\n"
            "- Estela de Jensen con el viento en una sola dirección; la estela por sectores de la rosa queda pendiente."
        )

    def ejecutar(self) -> None:
        st.set_page_config(page_title="Eólica en tierra", layout="wide")
        st.title("Eólica en tierra: recurso, turbina y parque")
        entradas = self.mostrarBarraLateral()
        if entradas is None:
            st.info("Elige o sube una serie de viento en la barra lateral.")
            return
        estado = self.calcular(entradas)
        if estado is None:
            return
        self.mostrarMetricas(estado)
        bytesFiguras = figuras(**entradas)
        pestanas = st.tabs(["Recurso", "Energía", "Parque", "Fórmulas", "Supuestos"])
        with pestanas[0]:
            self.mostrarRecurso(estado, bytesFiguras)
        with pestanas[1]:
            self.mostrarEnergia(estado, bytesFiguras)
        with pestanas[2]:
            self.mostrarParque(estado, bytesFiguras)
            self.guardar(estado, bytesFiguras)
        with pestanas[3]:
            self.mostrarFormulas()
        with pestanas[4]:
            self.mostrarSupuestos()


InterfazEolica().ejecutar()
