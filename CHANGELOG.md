# Historial de versiones

Este proyecto usa [versionado semántico](https://semver.org/lang/es/):
- **MAYOR:** cambia cómo se instala o se ejecuta, o la estructura.
- **MENOR:** se añade un módulo o una funcionalidad.
- **PARCHE:** correcciones.

Cada versión tiene su etiqueta (tag) de Git: `v1.0.0`, `v2.0.0`, etc.

Las versiones 1.0.0 a 3.0.0 se desarrollaron fuera de Git (octubre y noviembre de 2026) y se registraron después como commits independientes para conservar la trazabilidad. Las tres dan resultados idénticos en el cálculo del caudal de equipamiento.

## [Sin publicar]

## [4.4.0]: eólica en tierra y corrientes marinas

Añade la caracterización del recurso cinético (viento y agua de mar), la energía de una turbina y el parque eólico con estela, según la metodología de `docs/especificaciones/vientoCorrientes/`. Hidráulica, mareomotriz y solar sin cambios.

### Añadido
- **Especificación** en `docs/especificaciones/vientoCorrientes/`: metodología, adaptación a la plataforma con diez correcciones (A a J) y valores de referencia verificados (Escuintla, Cozumel y Providencia).
- **Datos:** serie horaria de NASA POWER de Providencia (2025, 50 m) en `data/eolica/` y reanálisis GLORYS12V1 diario de Cozumel (1993–2025) en `data/mar/`.
- **Núcleo común** (`energias/comun/recursoCinetico.py`): filtro IQR, estadísticos y densidades de potencia, Weibull por máxima verosimilitud sin scipy, Rayleigh, discretización hasta el percentil 99,999, turbina genérica con Cp ≤ 16/27, energía anual, factor de planta, validación con la serie y rosa de direcciones.
- **Eólica** (`energias/eolica/`): lectores de NASA POWER y de estación (CSV, con promedios horarios y media vectorial de la dirección), densidad del aire horaria o fija, extrapolación logarítmica al buje, perfil horario, estela de Jensen y parques en filas paralelas y tresbolillo (`AnalisisEolico`).
- **Corrientes marinas** (`energias/mar/corrientes.py`): lector de NetCDF de Copernicus Marine (producto por `subset:datasetId`, varios archivos, nivel y celda con agua más cercanos, validación del punto) y `AnalisisCorrientes` con climatología mensual y dirección del vector medio.
- **Gráficas** (`energias/comun/graficadorRecursoCinetico.py`) según la sección 9 de la metodología: serie, perfil horario, climatología, rosa, histograma con Weibull y Rayleigh, energía por intervalo y disposición del parque; coma decimal y 300 dpi.
- **Consola:** `scripts/ejecutarEolica.py` (Providencia con la GW 82/1500 a 100 m) y `scripts/ejecutarCorrientes.py` (Cozumel).
- **Interfaz:** páginas `5_Eolica.py` y `6_CorrientesMarinas.py`, con prefijos `eolica_` y `corrientes_`.
- **Dependencias:** xarray y netCDF4 (también como extra `mar` en `pyproject.toml`).
- **Pruebas:** `test_recursoCinetico.py`, `test_eolica.py`, `test_corrientes.py`, `test_graficadorRecursoCinetico.py` y pruebas de humo de las dos páginas.

### Cambiado
- `Graficos.guardarFigura` y `Graficos.figuraABytes` aceptan una resolución opcional (por defecto, 200 dpi como antes).

### Diferencias con la metodología
- Se discretiza siempre hasta el percentil 99,999 (corrección A); en Escuintla la energía cambia un 0,003 %.
- El punto se acepta dentro del rango del archivo ampliado en 1,5 celdas (corrección B), como exige el propio caso de Cozumel.
- La energía por intervalo se grafica con los intervalos de la discretización (Δv = 5 % de la media); agruparlos en clases fijas de 0,5 m/s creaba picos falsos.
- La estación se lee en CSV; un Excel debe guardarse antes como CSV.
- Pendientes: turbina por defecto de corrientes fuera de Cozumel, curva de potencia de fabricante y estela por sectores de la rosa (`especificacionPlataforma.md`, §5).

## [4.3.0]: diseño de turbinas hidráulicas

Añade al módulo hidráulico la altura neta de la tubería y la selección y el diseño de la turbina, a partir del libro del curso `Diseño_de_una_turbina.xlsx`. Los resultados de los módulos 1 a 3 no cambian.

### Añadido
- **Especificación** en `docs/especificaciones/hidraulica/turbinas/`: análisis hoja por hoja, tablas de selección, metodología del tubo de descarga, figuras y digitalización del gráfico de Agüera Soriano (2001).
- **Tubería forzada:** `DisenoTuberiaForzada.calcularAlturaNeta` (pérdida por fricción hf y altura neta Hn) y el parámetro `gravedad`. Resuelve el pendiente nº 2 del módulo 3.
- **Selección de turbina** (`seleccionTurbina.py`): velocidad específica ns y adimensional Ωs, velocidad sincrónica, tipos candidatos por ns con advertencia por salto y tabla de la Kaplan por salto como referencia.
- **Curvas de Agüera Soriano** (`curvasAguera.py`): rendimiento η* de Pelton, Francis y hélice/Kaplan, y relaciones de diseño de la Francis y la Kaplan, con advertencia fuera de su rango.
- **Turbinas:** `TurbinaPelton` (triángulos, rendimiento, chorro por inyector, cucharas y potencia), `TurbinaFrancis` (problema inverso con ángulos en grados y triángulos completos) y `TurbinaKaplan` (diámetros con el gráfico o con los coeficientes del Excel).
- **Gráficas** (`graficadorTurbinas.py`): selección por ns, curvas de Agüera con el ns marcado y triángulos de velocidad.
- **Consola:** `scripts/ejecutarTurbinas.py`.
- **Interfaz:** altura neta en la pestaña 3 y pestaña nueva «4. Turbina» en la página de la hidráulica.
- **Pruebas:** `test_seleccionTurbina.py`, `test_turbinaPelton.py`, `test_turbinaFrancis.py`, `test_turbinaKaplan.py`, `test_graficadorTurbinas.py`, altura neta en `test_disenoTuberiaForzada.py` y pruebas de humo de la pestaña 4.

### Cambiado
- La turbina de flujo cruzado se llama «Ossberger (Michell-Banki)»; `CalculadoraPotencia` acepta también «Ossberger» y «Michell-Banki» (K = 0,15).

### Diferencias con el libro de turbinas
- Los ángulos de la Francis se dan en grados (la hoja los daba en radianes rotulados como grados).
- La Kaplan toma z, Ca² y η* del gráfico de Agüera Soriano digitalizado; los valores leídos a mano del Excel pueden darse como entrada.
- El caballo de vapor es 735,49875 W en todos los cálculos.
- Pendientes: esquema único de eficiencias, diseño directo de la Francis, tubo de descarga y fuentes de varios coeficientes (`docs/contextoAplicativo.md`, §8).

## [4.2.0]: energía solar térmica y fotovoltaica

Añade el módulo solar a partir de los scripts y documentos de los cursos de energía solar de la maestría. Hidráulica y mareomotriz sin cambios.

### Añadido
- **Especificaciones** en `docs/especificaciones/solar/`: recurso solar, F-Chart para ACS y fotovoltaica por horas solares pico, con valores de referencia; alberca y concentrador quedan pendientes de confirmar sus fuentes.
- **Recurso solar** (`energias/solar/recursoSolar.py`): lector del TMY de NSRDB, posición del sol (Spencer; Duffie y Beckman) a la hora de cada registro, irradiancia en el plano inclinado (modelo isotrópico), barrido e inclinación óptima, radiación diaria y mensual y perfiles horarios. TMY de Ciudad de México en `data/solar/`.
- **Solar térmica** (`energias/solar/termica/fChartAcs.py`): demanda de ACS, casos de análisis y dimensionamiento por F-Chart con la correlación de Klein y corrección para ACS (por defecto) o la del informe del curso.
- **Fotovoltaica** (`energias/solar/fotovoltaica/horasSolaresPico.py`): energía útil, rendimiento específico y factor de planta por horas solares pico, con la radiación de NASA POWER o la del plano calculada con el TMY, eficiencia del inversor y unidad de energía.
- **Gráficas** (`energias/solar/graficadorSolar.py`) con matplotlib, en lugar de las de plotly de los scripts originales.
- **Consola:** `scripts/ejecutarSolarTermica.py` y `scripts/ejecutarFotovoltaica.py`.
- **Interfaz:** páginas `3_SolarTermica.py` y `4_Fotovoltaica.py`, con prefijos `solarTermica_` y `fotovoltaica_`.
- **Pruebas:** `test_recursoSolar.py`, `test_fChartAcs.py`, `test_horasSolaresPico.py`, `test_graficadorSolar.py` y pruebas de humo de las dos páginas.

### Diferencias con los scripts originales
- El acimut solar se calcula a la hora de cada registro del TMY (hh:30). El script original tomaba el de SunEarthTools a las hh:00; con la corrección, la inclinación óptima de Ciudad de México pasa de 18° a 19° y la radiación anual sube entre 0,3 % y 0,7 %.
- El F-Chart usa por defecto la correlación de Klein; la exponencial del informe, sin fuente publicada, queda como alternativa.
- El informe del F-Chart mezcla dos corridas del script (18° y latitud + 23,5°); la especificación documenta cuál es cuál.

## [4.1.1]: corrección de un aviso de polars

### Corregido
- `ProcesadorCaudales.asignarPeriodosAnuales` usaba `is_in` con una serie del mismo tipo, obsoleto en polars (`DeprecationWarning`); ahora pasa la serie con `implode()`. Los resultados no cambian.

## [4.1.0]: central mareomotriz

Añade el módulo de energías del mar con la central mareomotriz y el módulo común de economía. La hidráulica no cambia.

### Añadido
- **Economía común** (`energias/comun/economia.py`, `IndicadoresEconomicos`), reutilizable por todas las tecnologías: factor de valor presente de una anualidad vencida (vida útil si la tasa es 0), factor de recuperación de capital, valor presente de costos y de energía, y LCOE por valor presente. Valida vida útil > 0 y tasa ≥ 0.
- **Central mareomotriz** (`energias/mar/mareomotriz.py`, `CentralMareomotriz`), según `docs/especificaciones/mar/Calculo_mareomotriz_LCOE.md` (secciones 3.1 a 3.4):
  - pasos de agua por turbina y año según el tipo de marea (diurna o semidiurna) y la dirección (unidireccional o bidireccional);
  - energía potencial y útil anual (J, kWh, MWh y GWh) y potencia media;
  - LCOE por valor presente con los intermedios (FVP, CRF, valores presentes) y una tabla polars de escenarios (base, A: CAPEX +15 %, B: energía −10 %) con su variación frente al caso base;
  - barrido de sensibilidad del LCOE frente a la tasa de descuento, la eficiencia, el desnivel o el CAPEX;
  - ampliaciones de la sección 7: número de turbinas (multiplica energía, CAPEX y OPEX) y disponibilidad (multiplica la energía útil);
  - validaciones con `ValueError`; tipo de marea y dirección sin distinguir mayúsculas ni tildes;
  - moneda como etiqueta, EUR por defecto.
- **Gráficas** (`energias/mar/graficadorMareomotriz.py`): barras del LCOE por escenario y sensibilidad del LCOE con el valor base marcado.
- **Consola:** `scripts/ejecutarMareomotriz.py`, que imprime las salidas como la sección 4 de la especificación y guarda tablas y gráficas en `outputs/mareomotriz/`.
- **Interfaz:** página `interfaz/pages/2_Mareomotriz.py` con entradas, métricas, tablas, gráficas, fórmulas en LaTeX, supuestos y descargas en CSV, PNG y SVG.
- **Pruebas:** `test_economia.py`, `test_mareomotriz.py` (valores del Excel con tolerancia 1e-9, casos borde, validaciones y ampliaciones), `test_graficadorMareomotriz.py` y pruebas de humo de la página.
- `energias/comun/unidades.py`: `joulesAKWh`; `energias/comun/graficos.py`: formatos de eje en porcentaje y en millones.

### Notas
- No se implementan las fórmulas alternativas de K31, K36 y K41 del Excel (sección 3.5 de la especificación): subestiman el LCOE.
- Las etiquetas usan las unidades correctas: LCOE en moneda/kWh (y moneda/MWh) y CAPEX en moneda por turbina; las leyendas del Excel tenían erratas.

## [4.0.0]: reestructuración multitecnología

Cambia la estructura y la forma de instalar y ejecutar el aplicativo. Los resultados numéricos son idénticos a los de la 3.0.0.

### Añadido
- **Paquete instalable** `energias/` con `pyproject.toml` (`python -m pip install -e .`), que también configura `pytest`.
- **Módulos comunes** en `energias/comun/`:
  - `unidades.py` (`Unidades`): factores W/kW/MW/GW y Wh/kWh/MWh/GWh, conversión entre unidades de energía y J↔Wh.
  - `graficos.py` (`Graficos`): guardado de figuras en png y svg, conversión a bytes y formatos de eje.
- **Consola:** `scripts/ejecutarHidraulica.py`, con los parámetros editables que antes estaban al final de `analisisCaudalDiseno.py`.
- **Interfaz multipágina:** `interfaz/app.py` es la página de inicio (descripción de la plataforma y tecnologías disponibles) e `interfaz/pages/1_Hidraulica.py` contiene la interfaz de la hidráulica con sus tres pestañas.
- **Pruebas automáticas** con `pytest` en `tests/`:
  - regresión de la hidráulica con los valores de referencia de la 3.0.0 (dos casos del módulo 1, canal, tubería forzada y Colebrook);
  - módulos comunes;
  - pruebas de humo de cada página con `streamlit.testing.v1.AppTest`.
- Nueva dependencia: `pytest`.

### Cambiado
- Los módulos de cálculo pasan de `scripts/` a `energias/hidraulica/` (con `git mv`, conservando su historial) y usan imports absolutos.
- `Graficador` usa `energias.comun.graficos` para guardar, convertir a bytes y dar formato a los ejes; `CalculadoraPotencia` toma los factores de `energias.comun.unidades`.
- Los datos pasan a `data/hidraulica/` y las salidas a `outputs/hidraulica/`, que se crea al guardar.
- Las claves de `st.session_state` y de los widgets de la página de la hidráulica llevan el prefijo `hidraulica_`.
- `README.md` y `CLAUDE.md` describen la nueva instalación y ejecución.

## [3.0.0]: canal de derivación y tubería forzada

### Añadido
- **Módulo 2, canal de derivación** (`disenoCanal.py`): sección trapezoidal por Manning.
  - Dos modos: dimensionar la profundidad para Qe o verificar una sección dada.
  - Pendiente por cotas o directa.
  - Coeficiente n por material.
  - Número de Froude con clasificación del flujo.
  - Lados renombrados x, y, z, w; A solo para el área.
- **Módulo 3, tubería forzada** (`disenoTuberiaForzada.py`): diámetro económico iterativo con tolerancia (5 % por defecto).
  - Factor de fricción por Colebrook-White o Swamee-Jain, más laminar.
  - Tabla de rugosidad de 10 materiales.
  - Costo por metro con moneda elegible (USD por defecto, con tasa de cambio).
  - Espesor de la pared.
- **Gráficas:** sección del canal, diagrama de Moody con el punto de operación y convergencia del diámetro.
- **Interfaz:** pestañas "1. Caudal de equipamiento", "2. Canal de derivación" y "3. Tubería forzada". Fórmulas en LaTeX, descargas en PNG, SVG y CSV, y guardado en `outputs/`.
- **Especificación de origen:** `Canal_de_derivación_y_tubería_forzada.xlsx`, con estas correcciones:
  - unidades de ν y μ;
  - f calculado con el caudal de diseño;
  - diámetro económico iterado hasta converger.

## [2.0.0]: interfaz Streamlit y gráfica de energía diaria

### Añadido
- **Interfaz web** (`interfazStreamlit.py`):
  - **Barra lateral:** fuente, archivo de `data/` o subido, parámetros del cálculo.
  - **Resultados:** métricas, pestañas con las gráficas, tablas y descargas.
  - **Guardado** en `outputs/`.
  - **Errores:** mensajes cuando el archivo no corresponde a la fuente.
- **Gráfica y CSV de la energía generada por día** con el caudal de equipamiento óptimo (`energiaDiariaClasificada`, `energiaDiariaCaudalOptimo.csv`).

### Cambiado
- `AnalisisCaudalDiseno` separa el cálculo de la presentación: `calcular()`, `crearFiguras()` y `guardarResultados()`. `ejecutar()` (consola) las usa y da los mismos resultados.
- `Graficador` usa la API `Figure` de matplotlib (sin `pyplot`) y devuelve figuras en lugar de solo guardarlas.
- `AnalisisCaudalDiseno` acepta `rutaArchivo` para procesar archivos subidos.
- Nueva dependencia: `streamlit`.

## [1.0.0]: análisis de caudal de diseño por consola

### Añadido
- **Lectura de caudales diarios** de dos fuentes: IDEAM (Colombia, DHIME) y CONAGUA (México, con metadatos antes del encabezado). Busca el encabezado y lee en UTF-8 con respaldo en latin-1.
- **Periodos hidrológicos de octubre a septiembre:**
  - excluye el 29 de febrero;
  - exige un mínimo de días con dato por periodo (300 por defecto);
  - completa los días faltantes;
  - numera los días de 1 a 365.
- **Curvas de caudal clasificado** por periodo y promedio.
- **Energía anual por caudal de equipamiento:**
  - caudal mínimo técnico por tipo de turbina (factor K);
  - eficiencia por turbina y generador o eficiencia total;
  - paso automático de Qe según el caudal máximo;
  - unidades W, kW, MW o GW.
- **Identificación del Qe de energía máxima.**
- **Gráficas** en PNG y SVG (caudales por periodo, caudales clasificados con promedio punteado, energía anual contra Qe) y **CSV de resultados** en `outputs/`.
- **README** con la descripción, la instalación y los parámetros.
