# Viento y corrientes marinas: adaptación a la plataforma

Complemento de [`Metodologia_caracterizacion_velocidad_viento_agua.md`](Metodologia_caracterizacion_velocidad_viento_agua.md) (la «metodología»). La metodología rige el cálculo; este documento fija cómo se implementa en la plataforma, corrige los puntos que no funcionaban tal como estaban escritos y añade los valores de referencia verificados.

---

## 1. Decisiones

| Tema | Metodología | Plataforma |
|---|---|---|
| Ubicación | Paquete `recurso/` | Común en `energias/comun/recursoCinetico.py` (estadísticos, Weibull y Rayleigh, discretización, curva de potencia, energía); eólica en `energias/eolica/` (lector de estación y de NASA POWER, perfil logarítmico, rosa, estela de Jensen y parque); corrientes en `energias/mar/corrientes.py` (lector de Copernicus Marine) |
| Nombres | snake_case, dataclasses | camelCase y clases, como el resto del proyecto |
| Tablas | pandas | polars (xarray solo para leer el NetCDF) |
| scipy | Weibull por máxima verosimilitud, Γ y KS | **Sin scipy:** k por máxima verosimilitud con Newton sobre la ecuación de forma (numpy); Γ con `math.gamma`; estadístico KS con numpy. Reproduce los valores de la sección 11 (k = 4,907693 frente a 4,907675 de scipy en Escuintla; 5,694196 frente a 5,6942 en Cozumel) |
| Dependencias nuevas | xarray, netCDF4 | **xarray y netCDF4** (aprobadas) |
| Gráficas | Sección 9 | Se aplica la sección 9 en estos módulos: 300 dpi, coma decimal, sin dos ejes y, paleta indicada |
| Interfaz | — | Páginas `5_Eolica.py` y `6_CorrientesMarinas.py` |

---

## 2. Correcciones a la metodología

| # | Sección | Problema | Corrección |
|---|---|---|---|
| A | 6.1 | Con velocidad de corte se discretiza solo hasta v_corte y se exige \|Σp − 1\| ≤ 0,01. Si una parte de la distribución queda por encima del corte, la suma no llega a 1 y reducir Δv no lo arregla: la aplicación lanzaría un error en un sitio válido. Con k = 2 y c = 12 m/s, el 6,2 % del tiempo está por encima de 20 m/s | Discretizar **siempre** hasta el percentil 99,999 de la Weibull; la curva de potencia ya da 0 por encima del corte. La energía no cambia (P = 0 en ese tramo) y la verificación de Σp vuelve a tener sentido |
| B | 3.2, paso 4 | Exigir que el punto esté dentro del rango de coordenadas del archivo rechaza el propio caso de Cozumel: (20,5553; −86,9290) cae fuera de la latitud 20,5 y de las longitudes −87,17 a −87,00 del archivo | Aceptar el punto si está dentro del rango **ampliado en 1,5 celdas** (0,125°) por cada lado; fuera de ese margen, error con ambos rangos (así se sigue detectando el caso del signo de la longitud). La advertencia del paso 6 sigue igual |
| C | 3.2, paso 6 | No se dice cómo se mide la distancia a la celda | Distancia en grados, √(Δlat² + Δlon²), como en la verificación; se reporta también en km (con cos φ en la longitud). En Cozumel: 0,090° (9,6 km) |
| D | 8 y 11.1 | «Dirección media hacia» no define el promedio | Dirección del **vector de velocidad medio**: atan2(mean(uo), mean(vo)) = 41,90°. (Con vectores unitarios daría 41,55°.) Para el viento, media vectorial de los vectores unitarios (3.1) |
| E | 3.1 y 9.4 | Los sectores de la rosa no dicen dónde empiezan | Sectores **centrados** en 0°, 30°, … (viento: ±15°) y 0°, 22,5°, … (agua: ±11,25°). El Excel de Providencia usaba 0–30, 30–60, …, sin centrar |
| F | 3.1, paso 4 | La densidad horaria exige P y T, que NASA POWER no trae si no se descargan (Providencia solo tiene WD50M y WS50M) | Si faltan P o T, usar una densidad constante a partir de P y T fijas (por defecto 101,325 kPa y 15 °C; editables). Con densidad constante, P_real usa esa misma ρ |
| G | 6.3 | La validación cruzada (diferencia < 2 %) se dispara en el propio caso de Escuintla con Betz: +2,28 % | Mantener el umbral; la advertencia es esperable con 18 horas. Las pruebas la esperan |
| H | 4 | Fe = P_real/P_teo mezcla ρ horaria y ρ representativa (1,15366 frente a 1,15304 solo por velocidad, en Escuintla) | Se mantiene la definición de la metodología (es la de los valores esperados); se declara en la interfaz |
| I | 3.2, producto | El producto se identifica por el nombre del archivo, que el usuario puede cambiar (el de Cozumel se llama `velocidad_agua_diaria_1993-2025.nc`) | Identificarlo por el atributo global `subset:datasetId` (`cmems_mod_glo_phy_my_0.083deg_P1D-m_202311` en Cozumel) y, si falta, por el nombre del archivo |
| J | 5.1 | Si k < 1, f(0) es infinita | Validar k ≥ 1 para la discretización; con k < 1, error explicativo |

Notas sin cambio de cálculo: la extrapolación logarítmica corrige la velocidad, no la densidad (a 100 m la densidad baja ~1 %); se declara como supuesto.

---

## 3. Formatos de entrada

### 3.1 Viento

- **NASA POWER, horario** (`data/eolica/providenciaNasaPower2025.csv`): encabezado entre `-BEGIN HEADER-` y `-END HEADER-` (de donde se leen latitud, longitud y periodo), luego `YEAR,MO,DY,HR` y las columnas `WS<h>M` y `WD<h>M` (la altura de medición sale del nombre, p. ej. 50 m), y opcionalmente `T2M` (°C) y `PS` (kPa). Valor faltante: −999.
- **Estación** (CSV; un Excel se guarda antes como CSV, para no añadir otra dependencia): columnas de fecha-hora, velocidad (m/s), dirección (°) y, si hay, presión (kPa) y temperatura (°C); resolución horaria o menor (10 min → promedios horarios con media vectorial de la dirección).

### 3.2 Corrientes

- **Copernicus Marine, NetCDF** (`data/mar/cozumelGlorys12v1Diario1993a2025.nc`): GLORYS12V1 diario, 1993-01-01 a 2025-12-31 (12.053 días), 13 niveles (0,49 a 21,60 m), latitud 20,5 y longitudes −87,167, −87,083 y −87,000. Las tres celdas tienen agua.

---

## 4. Valores de referencia

Tolerancia relativa 1 × 10⁻³ salvo indicación.

### 4.1 Escuintla (sección 11.2 de la metodología): verificado

Se reproducen los 17 valores del viento, el filtro IQR (0 eliminados, límites 3,2438 y 12,5204 m/s) y el parque de 2 × 2 (con la corrección A la discretización llega al percentil 99,999, 14,3 m/s, en lugar del corte de 22 m/s: E1 pasa de 8.274,6 a 8.274,4 MWh, un 0,003 %, dentro de la tolerancia de 0,5 %; P(v > 22 m/s) = 1 × 10⁻⁴²):

| Cp | E1 (MWh) | Filas paralelas | Tresbolillo |
|---|---|---|---|
| Betz | 8.274,6 | 25.426,3 MWh; FP 0,48376; pérdidas 0,23180 | 33.098,4 MWh; FP 0,62973 |
| 0,45 | 6.800,1 | 20.357,5 MWh; FP 0,38732; pérdidas 0,25158 | 27.200,5 MWh; FP 0,51751 |

Validación cruzada: E_serie = 8.090,1 MWh con Betz (+2,28 %, advierte) y 6.695,5 MWh con Cp = 0,45 (+1,56 %).

### 4.2 Cozumel (sección 11.1): verificado con el NetCDF

Celda (20,5; −87,0) a 0,090°, nivel 13,467 m, n = 12.053. Se reproducen todos los valores: v̄ = 0,972908; σ = 0,199759; k = 5,694196; c = 1,051776 (c_mle = 1,050274); P_teo = 471,320; P_real = 528,403; Fe = 1,121114; v_cub = 1,010699; P_W = 528,428; P_R = 900,154 W/m²; Δv = 0,048645 (Σp = 0,999995, 34 puntos hasta 1,6154 m/s); P_nom = 4,273409 kW; **E = 9,526175 MWh/año**; E_serie = 9,559842 MWh/año (−0,35 %); FP = 0,254472; dirección media hacia 41,90°.

### 4.3 Providencia (NASA POWER 2025, 50 m): nuevo

Serie horaria de 8.760 registros (sin faltantes) en (13,3279; −81,3891). Densidad constante con P = 101,13 kPa y T = 28 °C, como en el Excel: ρ = 1,169875 kg/m³.

| Magnitud | Metodología corregida | Excel original |
|---|---|---|
| Filtro IQR | Q1 = 6,35; Q3 = 9,68; límites 1,355 y 14,675 m/s; 70 eliminados, 8.690 quedan | Igual |
| v̄ | 7,96446 m/s | Usa la mediana, 8,22 m/s (error nº 1) |
| σ e IT | 2,34074 m/s; 0,29390 | — |
| k | 3,95485 (máxima verosimilitud) | 3,4 (a ojo, error nº 2) |
| c | 8,79256 m/s | 9,14978 (con la mediana) |
| P_teo/A | 295,515 W/m² | 3.674,32 «MW» para A = π·60² (son kW, error nº 5) |
| P_real/A | 368,863 W/m² | 4.171,74 «MW» (kW) |
| Fe | 1,24820 | 1,13538 (con la mediana) |
| v_cub | 8,57535 m/s | «Rapidez eficaz» 8,7587 = mediana·Fe^½ (error nº 4) |
| P_W/A y P_R/A | 366,212 y 564,392 W/m² | — |
| Dirección predominante | 60° (ENE), 59,3 % del tiempo (sectores centrados) | Sector 60–90°, 58,4 % (sin centrar, sin filtrar) |

El Excel no define una turbina (solo el área de un rotor de 120 m); para la energía de Providencia se usa la turbina que elija el usuario (por defecto la del caso de Escuintla: GW 82/1500 con el buje a 100 m, que obliga a extrapolar desde 50 m con el factor 1,11154 para z₀ = 0,1 m).

---

## 5. Pendiente de decisión

- Turbina por defecto para las corrientes fuera del caso de Cozumel y curva de potencia con datos de fabricante (hoy, curva genérica con Cp).
- Estela por sector de la rosa (la metodología la deja como extensión opcional).
