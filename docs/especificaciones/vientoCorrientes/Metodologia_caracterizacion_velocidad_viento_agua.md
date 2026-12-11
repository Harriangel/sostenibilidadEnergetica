# Metodología de caracterización de la velocidad y estimación de la energía anual: viento y corrientes marinas

Especificación para implementar en una aplicación de Python el análisis del recurso para dos fluidos: **(i) viento** y **(ii) agua de mar** (corrientes). Ambos siguen el mismo flujo; el viento añade la extrapolación a la altura del buje y el efecto estela:

```
Datos de entrada → preprocesamiento → estadísticos y potencia teórica → ajuste de Weibull (y Rayleigh ilustrativa)
→ discretización de la distribución → curva de potencia de la turbina → energía anual y factor de planta
→ [solo viento] efecto estela por disposición de turbinas
```

Recoge la metodología de dos actividades académicas (diseño de un parque eólico en Escuintla, Guatemala, y piloto de corrientes marinas en Cozumel, México) con las correcciones acordadas sobre los libros de Excel originales (sección 10).

**Convenciones:** unidades del SI en el código (m, m/s, kg/m³, W, Wh, Pa, K), con conversión solo para mostrar resultados. En la prosa y las tablas de este documento se usa coma decimal; en el código, punto.

---

## 1. Estructura sugerida

```
recurso/
├── modelos.py          # dataclasses: Turbina, Fluido, Sitio, Disposicion, Resultado
├── lectura_viento.py   # CSV/Excel de estación → serie horaria
├── lectura_agua.py     # NetCDF de Copernicus Marine → serie diaria en un punto
├── estadistica.py      # filtro IQR, estadísticos, potencia teórica, factor de energía
├── distribuciones.py   # ajuste de Weibull (MLE), Rayleigh, discretización
├── energia.py          # curva de potencia, energía anual, factor de planta
├── estela.py           # Jensen-Katić, disposiciones, energía del parque
├── graficas.py         # gráficas de la sección 9
└── tests/              # pruebas de la sección 11
```

Dependencias: `numpy`, `pandas`, `scipy`, `xarray`, `netCDF4`, `matplotlib`.

---

## 2. Datos de entrada

### 2.1. Turbina (común a ambos fluidos)

| Parámetro | Símbolo | Unidad | Valor por defecto | Validación |
|---|---|---|---|---|
| Diámetro del rotor | D | m | — (obligatorio) | > 0 |
| Área barrida | A = π·D²/4 | m² | Calculada | — |
| Coeficiente de potencia | Cp | — | **16/27 ≈ 0,593 (límite de Betz)** | 0 < Cp ≤ 16/27 (error si lo supera) |
| Velocidad de arranque | v_arr | m/s | — (obligatorio) | ≥ 0 |
| Velocidad nominal | v_nom | m/s | — | > v_arr |
| Potencia nominal | P_nom | W | Opcional. Si no se da: ½·ρ·A·Cp·v_nom³ | Se requiere v_nom o P_nom |
| Velocidad de corte | v_corte | m/s | Opcional (sin corte si no se da) | > v_nom |
| Altura del buje (viento) | z_h | m | — (obligatorio para viento) | > z₀ |
| Profundidad del eje (agua) | z_eje | m | — (obligatorio para agua) | > 0 |
| Disponibilidad | Dsp | — | 1,0 (viento); 0,85 (agua) | 0 < Dsp ≤ 1 |
| Número de turbinas | n | — | 1 | ≥ 1 |
| Coeficiente de empuje (estela) | C_T | — | 0,88 | 0 < C_T < 1 |

**Cp como parámetro.** El valor por defecto y máximo es el límite de Betz. Con el límite de Betz la energía es un máximo teórico: la interfaz debe advertir que los rotores reales tienen Cp de 0,35 a 0,50 (Ben Elghali et al., 2010) y permitir cambiarlo.

### 2.2. Viento

| Parámetro | Símbolo | Unidad | Valor por defecto | Fuente |
|---|---|---|---|---|
| Serie de medición | t, v, θ, P, T | fecha-hora, m/s, °, kPa, °C | — | Estación o base de datos (CSV/Excel) |
| Altura de medición | z_med | m | — (obligatorio) | Metadatos de la estación |
| Longitud de rugosidad | z₀ | m | 0,1 (pocos árboles) | Tabla 1 |
| Constante del aire seco | R | J/(kg·K) | 287,05 | Constante |
| Filtro IQR | — | — | Activado | Sección 3.1 |

*Tabla 1: Longitud de rugosidad z₀ por tipo de terreno.*

| Terreno | z₀ (m) |
|---|---|
| Muy liso, hielo o lodo | 0,00001 |
| Mar abierto en calma | 0,0002 |
| Superficie arenosa (blown surface) | 0,0005 |
| Superficie nevada | 0,003 |
| Césped | 0,008 |
| Pasto áspero | 0,01 |
| Barbecho | 0,03 |
| Cultivos | 0,05 |
| Pocos árboles | 0,10 |
| Muchos árboles, pocos edificios | 0,25 |
| Bosque | 0,5 |
| Suburbios | 1,5 |
| Centro urbano, edificios altos | 3,0 |

### 2.3. Agua de mar (corrientes)

| Parámetro | Símbolo | Unidad | Valor por defecto | Fuente |
|---|---|---|---|---|
| Archivo(s) NetCDF | — | — | — | Copernicus Marine (sección 3.2) |
| Coordenadas del sitio | lat, lon | grados decimales (lon negativa al oeste) | — | Usuario |
| Densidad del agua de mar | ρ | kg/m³ | 1.023,6 | Alcérreca-Huerta et al. (2019); editable |
| Filtro IQR | — | — | Desactivado | Sección 3.2 |

---

## 3. Preprocesamiento

### 3.1. Viento (serie de estación)

1. **Lectura y limpieza.** Leer la serie, convertir a `datetime`, ordenar, eliminar duplicados y registros con v < 0 o NaN.
2. **Promedios horarios.** Si la resolución es menor que 1 h (p. ej., 10 min), agrupar por fecha y hora:
   - v, P y T: media aritmética.
   - **Dirección: media vectorial**, nunca la media aritmética de los ángulos (350° y 10° deben dar 0°, no 180°):
     ```python
     rad = np.radians(theta)
     theta_h = (np.degrees(np.arctan2(np.mean(np.sin(rad)), np.mean(np.cos(rad)))) + 360) % 360
     ```
3. **Filtro IQR** (activado por defecto para mediciones de estación), sobre la velocidad horaria:
   - Q1 y Q3 (percentiles 25 y 75), RIC = Q3 − Q1.
   - Se conservan los registros con Q1 − 1,5·RIC ≤ v ≤ Q3 + 1,5·RIC.
   - Reportar cuántos registros se eliminaron y los límites usados.
4. **Densidad del aire en cada hora** (ley de los gases ideales):
   ρ_t = P_t·1000 / [R·(T_t + 273,15)]    con P en kPa y T en °C.
   Para la energía se usa la **densidad representativa**: ρ = P̄·1000 / [R·(T̄ + 273,15)], con P̄ y T̄ medias de la serie.
5. **Extrapolación a la altura del buje** (solo si |z_med − z_h| > 0,5 m), con la ley logarítmica:
   v(z_h) = v(z_med) · ln(z_h/z₀) / ln(z_med/z₀)
   Se aplica a cada registro **antes** del ajuste de la distribución. Si z_med = z_h, no se extrapola.
6. **Rosa de vientos.** 12 sectores de 30° con convención meteorológica (dirección **desde** la que sopla el viento). Frecuencia = horas en el sector / horas totales. El **sector predominante** es el de mayor frecuencia; su centro es la dirección de diseño para la estela (sección 7).

### 3.2. Agua de mar (archivos NetCDF de Copernicus Marine)

**Productos admitidos** (malla de 1/12° ≈ 8–9 km, promedios diarios):

| Producto | Identificador en el nombre del archivo | Periodo | Uso |
|---|---|---|---|
| GLORYS12V1, reanálisis multianual | `cmems_mod_glo_phy_my_0.083deg_P1D-m` | 1993 en adelante | **Por defecto** (serie larga) |
| Análisis y pronóstico | `cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m` | ~2022 en adelante | Opcional |

**Estructura del archivo:**

| Elemento | Contenido |
|---|---|
| Dimensiones | `time`, `depth`, `latitude`, `longitude` |
| Variables | `uo` (componente hacia el este, m/s) y `vo` (hacia el norte, m/s) |
| Celdas de tierra | NaN en todos los tiempos |

**Procedimiento:**

1. **Abrir** con `xarray.open_dataset`. Si se cargan varios archivos del mismo producto, concatenar por `time` y eliminar fechas duplicadas.
2. **No mezclar productos.** En Cozumel, en el periodo común, el reanálisis y el análisis-pronóstico dieron medias de 0,96 y 0,65 m/s en la misma celda (correlación de 0,74), porque ubican el núcleo de la corriente en celdas distintas. Si el usuario carga ambos, analizarlos por separado.
3. **Excluir pronósticos.** En el producto `anfc`, descartar las fechas posteriores a la fecha de descarga (o a hoy).
4. **Validar las coordenadas.** Verificar que el punto pedido esté dentro del rango de `latitude` y `longitude` del archivo. Si no lo está, lanzar un error que muestre ambos rangos. *Caso real:* un archivo se descargó con longitudes positivas (86,92° E, golfo de Bengala) en lugar de negativas (86,92° O, Caribe).
5. **Seleccionar el nivel** más cercano a z_eje: `ds.sel(depth=z_eje, method="nearest")`. Reportar la profundidad real del nivel.
6. **Seleccionar la celda**: la celda con agua (sin NaN en ningún tiempo) más cercana a (lat, lon). Si su distancia supera 1,5 celdas (~0,125°), advertir que el punto puede estar en la sombra de la costa. Reportar las coordenadas de la celda usada.
7. **Calcular velocidad y dirección:**
   ```python
   v = np.sqrt(uo**2 + vo**2)                                # m/s
   theta = (np.degrees(np.arctan2(uo, vo)) + 360) % 360      # dirección HACIA la que fluye
   ```
8. **Sin filtro IQR** por defecto: un reanálisis no tiene errores de sensor, y los días de corriente débil o fuerte son eventos reales (en Cozumel el filtro habría eliminado 254 días reales y cambiado la potencia en 0,7 %).
9. **Rosa de corrientes:** 16 sectores de 22,5°, convención oceanográfica (dirección **hacia** la que fluye).
10. **Gráficas:** ver la sección 9.

**Limitaciones que la aplicación debe declarar:**
- La malla de ~9 km no resuelve chorros estrechos junto a la costa (en Cozumel, de 200–250 m de ancho).
- Los promedios diarios suavizan la variación dentro del día, así que el factor de energía resulta algo menor que con datos horarios.

---

## 4. Estadísticos y potencia teórica

Con la serie preprocesada (v_t, t = 1…N):

| Magnitud | Fórmula | Unidad |
|---|---|---|
| Velocidad media | v̄ = (1/N)·Σ v_t | m/s |
| Desviación estándar | σ (muestral, ddof = 1) | m/s |
| Intensidad de turbulencia (viento) | IT = σ / v̄ | — |
| Densidad de potencia **teórica** | P_teo/A = ½·ρ·v̄³ | W/m² |
| Densidad de potencia **real** | P_real/A = (1/N)·Σ ½·ρ_t·v_t³ (agua: ρ constante) | W/m² |
| Factor de energía | Fe = P_real / P_teo | — |
| Velocidad cúbica media | v_cub = v̄·Fe^(1/3) | m/s |
| Densidad de potencia con Weibull | P_W/A = ½·ρ·c³·Γ(1 + 3/k) | W/m² |
| Densidad de potencia con Rayleigh | P_R/A = ½·ρ·(6/π)·v̄³ | W/m² |

El factor de energía corrige que la potencia depende del cubo de la velocidad: el promedio de los cubos siempre es mayor que el cubo del promedio. Con Weibull también puede calcularse como Fe = Γ(1 + 3/k) / Γ(1 + 1/k)³. Con Rayleigh es fijo en 6/π ≈ 1,91.

---

## 5. Ajuste de las distribuciones

### 5.1. Weibull (distribución de trabajo)

f(v) = (k/c)·(v/c)^(k−1)·exp[−(v/c)^k]

1. **Forma k por máxima verosimilitud** sobre las velocidades positivas, con localización fija en cero:
   ```python
   from scipy import stats, special
   k, _, c_mle = stats.weibull_min.fit(v[v > 0], floc=0)
   ```
2. **Escala c a partir de la velocidad media histórica** (decisión de la actividad):
   c = v̄ / Γ(1 + 1/k)
   Reportar también c_mle como referencia; la diferencia suele ser < 0,5 %.
3. **Bondad de ajuste:** reportar el estadístico de Kolmogórov-Smirnov (`stats.kstest(v, "weibull_min", args=(k, 0, c_mle))`). Es un diagnóstico interno; no tiene que aparecer en los informes.

### 5.2. Rayleigh (solo ilustrativa)

Es Weibull con k = 2. Se define con la velocidad media:

f(v) = (π/2)·(v/v̄²)·exp[−(π/4)·(v/v̄)²]    equivalente a `stats.rayleigh(scale=v̄/np.sqrt(np.pi/2))`

Se grafica junto a Weibull y al histograma para mostrar por qué se descarta. **No se usa para la energía.** Con una corriente oceánica persistente (k ≈ 5,7) sobreestima la potencia en un 70 %; con viento (k ≈ 2–5) el error depende del sitio.

### 5.3. Comparación gráfica

El histograma debe estar en **densidad**: frecuencia relativa del intervalo / Δv (`density=True` en matplotlib). Comparar la frecuencia relativa por intervalo con f(v) sin dividir entre Δv distorsiona las alturas por un factor Δv.

---

## 6. Energía anual a partir de la distribución

### 6.1. Discretización

1. **Ancho del intervalo:** Δv = 0,05·v̄ (5 % de la velocidad media).
2. **Puntos:** v_i = i·Δv, i = 0, 1, …, hasta v_max:
   - v_max = v_corte, si la turbina tiene velocidad de corte;
   - si no, el percentil 99,999 de la Weibull ajustada.
3. **Probabilidad de cada punto:** p_i = f(v_i)·Δv.
4. **Verificación:** |Σ p_i − 1| ≤ 0,01. Si no se cumple, reducir Δv a la mitad y repetir, con un máximo de 6 iteraciones; si sigue sin cumplirse, lanzar un error.

*Referencia:* con Δv = 0,5 m/s fijo (el de los Excel), en Cozumel (v̄ ≈ 1 m/s) Σp_i = 1,15 y la energía salía sobreestimada en un 20 %.

### 6.2. Curva de potencia genérica

```python
def potencia_turbina(v, rho, A, cp, v_arr, v_nom=None, p_nom=None, v_corte=None):
    """Potencia eléctrica [W] para un arreglo de velocidades."""
    if not 0 < cp <= 16/27:
        raise ValueError("Cp debe estar en (0, 16/27]")
    p_aero = 0.5 * rho * A * cp * v**3
    if p_nom is None:
        p_nom = 0.5 * rho * A * cp * v_nom**3
    p = np.minimum(p_aero, p_nom)        # límite nominal DESPUÉS de aplicar Cp
    p = np.where(v < v_arr, 0.0, p)
    if v_corte is not None:
        p = np.where(v >= v_corte, 0.0, p)
    return p, p_nom
```

### 6.3. Energía, potencia media y factor de planta

E_anual = Dsp · 8.760 h · Σ_i P(v_i)·p_i    [Wh/año]

| Salida | Fórmula |
|---|---|
| Energía por m² de rotor | E_anual / (A·Dsp) en kWh/(m²·año), antes de disponibilidad |
| Potencia media | P̄ = E_anual / 8.760 h |
| Factor de planta | FP = E_anual / (n·P_nom·8.760 h) |

**Validación cruzada (recomendada):** calcular también E_serie = Dsp·8.760·mean(P(v_t)) con la serie directa. La diferencia con el resultado de la distribución debe ser < 2 %; si es mayor, advertir que el ajuste de Weibull no representa bien la serie.

---

## 7. Efecto estela (solo viento)

### 7.1. Disposición de las turbinas (directrices de diseño)

1. **Orientación:** las filas se alinean **perpendiculares a la dirección predominante** del viento (sector predominante de la rosa, sección 3.1).
2. **Tipos de disposición:**
   - **Filas paralelas:** filas alineadas una detrás de otra; las turbinas de cada fila reciben la estela de la fila anterior.
   - **Triangular o tresbolillo:** filas escalonadas, desplazadas la mitad de la separación transversal, para mitigar la estela.
3. **Separaciones por defecto:** 5D en la dirección del viento (longitudinal) y 3D en la perpendicular (transversal). Rango de referencia: 4D a 9D. Advertir si la longitudinal es < 5D o la transversal < 3D.
4. **Entrada alternativa:** coordenadas (x, y) de cada turbina en metros, para disposiciones irregulares.

**Generador de disposiciones** (coordenadas en el sistema del viento: x a favor del viento, y transversal):

```python
def disposicion(tipo, filas, por_fila, s_long, s_trans):
    xy = []
    for f in range(filas):
        desplaz = s_trans / 2 if (tipo == "tresbolillo" and f % 2 == 1) else 0.0
        for t in range(por_fila):
            xy.append((f * s_long, t * s_trans + desplaz))
    return xy
```

Si las coordenadas vienen en un sistema geográfico (este, norte), se rotan para que el eje x apunte hacia donde va el viento. La dirección meteorológica θ_m indica desde dónde sopla, así que el viento va hacia θ_m + 180°.

### 7.2. Modelo de Jensen (Katić et al.)

| Magnitud | Fórmula |
|---|---|
| Constante de decaimiento | k_w = 0,5 / ln(z_h/z₀). Referencias: ≈ 0,075 en tierra; 0,04–0,05 en el mar |
| Diámetro de la estela a la distancia x | D_w(x) = D + 2·k_w·x |
| Déficit de velocidad en la estela | δ(x) = (1 − √(1 − C_T)) / (1 + 2·k_w·x/D)² |
| Velocidad dentro de la estela | v(x) = v₀·[1 − δ(x)] |

**Corrección importante:** el denominador es **(1 + 2·k_w·x/D)²**, coherente con D_w = D + 2·k_w·x, porque equivale a (D/D_w)². Los Excel y el informe usaban 1 + (2·k_w·x/D)², que casi duplica el déficit: con k_w = 0,072, C_T = 0,88 y x = 5D, el déficit correcto es 0,220 y no 0,429.

### 7.3. Superposición y combinación de estelas

Para cada turbina j y cada turbina i situada aguas arriba (x_j > x_i):

1. dx = x_j − x_i; dy = |y_j − y_i|; radio de la estela r_w = D_w(dx)/2; radio del rotor R = D/2.
2. **Fracción del rotor dentro de la estela**, f_ij = área de intersección de dos círculos (r_w, R, distancia dy) / (π·R²):
   - f = 0 si dy ≥ r_w + R;
   - f = 1 si dy ≤ r_w − R.
3. Déficit parcial: δ_ij = δ(dx)·f_ij.
4. **Combinación (suma cuadrática):** δ_j = √(Σ_i δ_ij²).
5. Velocidad efectiva de la turbina j: v_j = v·(1 − δ_j).

Con C_T constante, δ_j no depende de v, así que se calcula una sola vez por turbina.

Este procedimiento reproduce los casos de la actividad:
- **Tresbolillo:** la fila siguiente, a 5D y desplazada 1,5D, queda fuera de la estela, porque D_w = 1,72D y 1,5D > 0,86D + 0,5D.
- **Filas paralelas y la fila a 10D en tresbolillo:** quedan completamente dentro de la estela.

### 7.4. Energía del parque

Para cada turbina j, aplicar la sección 6 con las velocidades de la distribución afectadas por su déficit:

E_j = Dsp · 8.760 · Σ_i P(v_i·(1 − δ_j))·p_i    E_parque = Σ_j E_j

| Salida | Fórmula |
|---|---|
| Energía sin estela | E_libre = n·E_1 (E_1: turbina con δ = 0) |
| Pérdidas por estela | 1 − E_parque / E_libre |
| Factor de planta del parque | FP = E_parque / (n·P_nom·8.760) |

**Supuesto declarado:** todo el viento llega desde la dirección predominante. Extensión opcional, no prioritaria: repetir el cálculo para cada sector de la rosa, con la orientación de ese sector, y ponderar por su frecuencia.

---

## 8. Salidas de la aplicación

| Grupo | Salidas |
|---|---|
| Datos | Registros leídos, eliminados por IQR, periodo, celda y nivel usados (agua), altura y factor de extrapolación (viento) |
| Estadísticos | v̄, σ, IT, percentiles 10–50–90, máximo, dirección predominante, rosa |
| Potencia | P_teo/A, P_real/A, Fe, v_cub, P_W/A, P_R/A |
| Distribución | k, c, c_mle, estadístico de KS, Δv, Σp_i |
| Energía | E/A (kWh/m²·año), E_anual, P̄, P_nom, FP, E_serie y su diferencia |
| Estela | δ_j por turbina, E_j, E_parque, E_libre, pérdidas, FP del parque |
| Gráficas | Las de la sección 9 |

---

## 9. Gráficas

### 9.1. Reglas generales

- **Librería:** `matplotlib`. Cada función devuelve un objeto `Figure` (sin `plt.show()`), para que la aplicación lo muestre o lo exporte.
- **Exportación:** PNG a 300 dpi; SVG opcional.
- **Tamaños:** 7,2 × 3,2 in (ancho completo) o 3,3 × 2,3 in (versión compacta para informes a dos columnas). La versión compacta usa fuente de 7 pt y la completa de 10 pt.
- **Idioma y números:** títulos y etiquetas en español, con unidades en cada eje. Las etiquetas numéricas usan **coma decimal**:
  ```python
  from matplotlib.ticker import FuncFormatter
  COMA = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
  ax.yaxis.set_major_formatter(COMA)
  ```
- **Estilo:**
  - Rejilla clara solo en el eje y; sin bordes superior ni derecho; leyendas sin marco.
  - **Nunca dos ejes y** en una misma gráfica: dos magnitudes distintas van en paneles apilados con eje x compartido.
- **Colores:**
  - Serie principal: azul `#257de0`. Serie secundaria (Rayleigh, con estela): naranja `#f47230`. Referencias (medias, umbrales): gris `#666666` discontinuo.
  - Clases de velocidad de la rosa: escala secuencial de un solo tono, de claro a oscuro: `#cfe3fa`, `#9cc5f2`, `#5fa1e8`, `#257de0`, `#13489c`.
- **Nota de fuente** bajo cada figura en los informes, por ejemplo: «Elaboración propia con datos de GLORYS12V1».

### 9.2. Serie histórica

La resolución se elige según la duración del periodo, igual para ambos fluidos:

| Duración del periodo | Línea delgada (alfa 0,45) | Línea gruesa |
|---|---|---|
| < 7 días | Dato original (horario o diario) | — |
| 7 días a 1 año | Promedio diario | Media móvil de 7 días |
| > 1 año | Promedio mensual | Media móvil de 365 días (centrada) |

- Eje x: fecha. Eje y: velocidad (m/s), desde 0.
- Línea horizontal gris discontinua en v̄, rotulada «Media: x,xx m/s».

### 9.3. Valores promedio

**Viento: perfil horario (0 a 23 h).** Dos figuras de dos paneles apilados con el eje x compartido (hora del día):
1. Velocidad media por hora (m/s) y temperatura media por hora (°C).
2. Densidad de potencia media por hora, ½·ρ_t·v_t³ (W/m²), y densidad del aire media por hora (kg/m³).

Línea con marcadores de ≥ 5 pt en cada panel. Si el periodo supera un año, añadir también la climatología mensual descrita para el agua.

**Agua: climatología mensual** (los datos son diarios, así que no hay perfil horario):
- Media mensual: línea azul con marcadores.
- Banda de percentiles 10–90: relleno azul con alfa 0,15.
- Media anual: línea gris discontinua.
- Eje x con los meses abreviados (E, F, M, …).

### 9.4. Rosa de vientos y de corrientes

| Parámetro | Viento | Agua |
|---|---|---|
| Sectores | 12 de 30° | 16 de 22,5° |
| Convención | Dirección **desde** la que sopla (meteorológica) | Dirección **hacia** la que fluye (oceanográfica) |
| Clases de velocidad (m/s), configurables | < 3; 3–6; 6–9; 9–12; ≥ 12 | < 0,4; 0,4–0,6; 0,6–0,8; 0,8–1,0; ≥ 1,0 |

- Gráfica polar con el norte arriba y sentido horario (`set_theta_zero_location("N")`, `set_theta_direction(-1)`).
- Barras apiladas por clase de velocidad; el radio es el % del tiempo.
- Etiquetas N, NE, E, SE, S, SO, O, NO, y leyenda «Velocidad (m/s)» fuera del círculo.
- El subtítulo indica la convención y el sector predominante con su porcentaje.

### 9.5. Histograma con distribuciones

- **Ancho de las barras**, configurable: 0,5 m/s para el viento y 0,05 m/s para el agua.
- **Barras en densidad** (`density=True`), en azul claro `#C9DDF5`.
- **Curvas superpuestas:**
  - Weibull ajustada: línea azul continua, con k y c en la leyenda.
  - Rayleigh: línea naranja discontinua.
- **Líneas verticales:** v̄ (gris discontinua) y v_arr (gris punteada).
- **Panel inferior opcional,** con el eje x compartido: aporte de cada intervalo a la energía, en % de Σ P(v_i)·p_i. Muestra que los intervalos más rápidos aportan más energía de lo que indica su frecuencia.

### 9.6. Energía por intervalo de velocidad

- Barras de energía anual (MWh/año) agrupadas en los mismos intervalos del histograma (§9.5), sumando los p_i de la discretización (§6.1).
- **Agua:** una serie.
- **Viento:** dos series, turbina libre y turbina con estela. Si hay varios déficits distintos, una serie por cada valor de δ_j distinto de cero.
- Línea vertical en v_arr y, si existe, en v_corte.

### 9.7. Disposición del parque y estelas (solo viento)

- **Vista en planta en el sistema del viento:** eje x a favor del viento y eje y transversal, ambos en múltiplos de D.
- **Turbinas:** círculos de ≥ 8 pt. Las libres (δ_j = 0) en azul, las afectadas en naranja, con su déficit rotulado (p. ej., «δ = 0,22»).
- **Estelas:** desde cada turbina, los dos bordes de la estela (y ± D_w(x)/2) en línea delgada gris hasta el final del parque.
- **Viento:** flecha con la dirección de diseño y su valor en grados.
- Una figura por disposición evaluada (filas paralelas y tresbolillo), con la misma escala para compararlas.

### 9.8. Firmas sugeridas y pruebas

```python
def graficar_serie(serie: pd.Series, fluido: str, compacta: bool = False) -> Figure: ...
def graficar_perfil_horario(df_horario: pd.DataFrame) -> tuple[Figure, Figure]: ...    # solo viento
def graficar_climatologia(serie: pd.Series, compacta: bool = False) -> Figure: ...
def graficar_rosa(velocidad, direccion, fluido: str, clases=None) -> Figure: ...
def graficar_histograma(v, k, c, v_arr, ancho=None, panel_energia=False) -> Figure: ...
def graficar_energia_intervalos(v_i, p_i, P_libre, P_estela=None, ancho=None) -> Figure: ...
def graficar_disposicion(xy, D, k_w, deficits, direccion) -> Figure: ...               # solo viento
```

Pruebas mínimas con los datos de la sección 11:
- Cada función devuelve una `Figure` sin error, con datos de viento y de agua.
- La suma de los porcentajes de todos los sectores de la rosa es 100 % ± 0,1.
- La integral del histograma (Σ densidad × ancho) es 1 ± 0,001.
- La suma de las barras de energía por intervalo es igual a E_anual ± 0,1 %.
- El formateador de los ejes convierte 0.5 en «0,5».
- En la disposición de 2 × 2 en filas paralelas, dos turbinas aparecen como afectadas con δ = 0,22; en tresbolillo, ninguna.

---

## 10. Correcciones respecto a los libros de Excel originales

| # | En los Excel | Corrección en la aplicación |
|---|---|---|
| 1 | c se calculaba con la mediana (Providencia) | c = v̄ / Γ(1 + 1/k) con la **media** |
| 2 | k se ajustaba a ojo (k = 3,4 y k = 4) | k por máxima verosimilitud |
| 3 | Histograma por intervalo comparado con f(v) | Histograma en densidad (dividido entre Δv) |
| 4 | Rapidez eficaz = v̄·Fe^(1/2) | Velocidad cúbica media = v̄·Fe^(1/3) |
| 5 | W/1000 rotulado como MW | Unidades explícitas (W, kW, MW) |
| 6 | `MIN(P_nom; ½ρAv³)·0,593`: límite antes de Cp y Cp fijo en Betz | `MIN(P_nom; ½ρA·Cp·v³)` con Cp como parámetro |
| 7 | Δv fijo de 0,5 m/s | Δv = 5 % de v̄ y verificación de Σp_i = 1 ± 0,01 |
| 8 | Dirección horaria con media aritmética de ángulos | Media vectorial |
| 9 | Déficit de Jensen con 1 + (2k_w·x/D)² | (1 + 2k_w·x/D)² |
| 10 | Sin extrapolación a la altura del buje | Ley logarítmica si z_med ≠ z_h |
| 11 | Estela en todo o nada | Fracción de área del rotor dentro de la estela y suma cuadrática |

---

## 11. Pruebas de aceptación

Tolerancia relativa: 1 × 10⁻³ salvo que se indique otra.

### 11.1. Agua: Cozumel (GLORYS12V1, 1993–2025)

Archivo `cmems_mod_glo_phy_my_0.083deg_P1D-m_1795972727028.nc`; sitio (20,5553; −86,9290); z_eje = 13,5 m; ρ = 1.023,6; D = 3 m; **Cp = 0,35**; v_arr = 0,69; v_nom = 1,5; sin v_corte; Dsp = 0,85.

```python
ESPERADO_AGUA = {
    "celda": (20.5, -87.0),          # nivel real 13.467 m
    "n": 12053,
    "v_media": 0.97291,
    "sigma": 0.19976,
    "k": 5.6942,
    "c": 1.05178,                    # c_mle = 1.05028
    "P_teorica": 471.32,             # W/m2
    "P_real": 528.40,                # W/m2
    "Fe": 1.12111,
    "v_cubica": 1.01070,
    "PD_weibull": 528.43,            # W/m2
    "PD_rayleigh": 900.15,           # W/m2
    "dv": 0.048645,
    "P_nom_kW": 4.2734,
    "E_MWh": 9.5263,                 # tolerancia 0.5 %
    "E_serie_MWh": 9.5598,           # diferencia con E_MWh < 2 %
    "FP": 0.25448,
    "dir_media_hacia": 41.9,         # grados
}
# Con Cp por defecto (Betz): P_nom = 7.2354 kW; E = 16.129 MWh/año
```

En el informe de la actividad la energía fue de 9,59 MWh/año porque se usó Δv = 0,05 m/s fijo. Con la regla del 5 % es de 9,53 MWh/año; la diferencia, de 0,7 %, se debe a la discretización.

### 11.2. Viento: Escuintla (18 promedios horarios del 13/11/2025)

```python
v   = [6.87, 7.746667, 10.661667, 5.983333, 6.673333, 7.95, 9.071667, 6.061667, 8.951667,
       11.448333, 6.258333, 7.246667, 8.153333, 9.486667, 7.0, 8.87, 10.283333, 4.43]
P   = [100.57, 99.243333, 99.813333, 99.931667, 99.866667, 100.618333, 99.846667, 100.438333, 100.446667,
       99.913333, 100.313333, 100.641667, 100.561667, 100.718333, 100.046667, 99.3, 99.76, 99.23]
T   = [18.88, 29.128333, 23.471667, 27.161667, 27.658333, 26.291667, 23.183333, 24.838333, 25.093333,
       26.153333, 26.948333, 29.151667, 21.921667, 25.808333, 27.458333, 28.798333, 28.455, 28.96]
# Turbina Goldwind GW 82/1500: D = 82.3 m, z_h = 100 m (= z_med), P_nom = 1.5 MW,
# v_arr = 3, v_corte = 22, z0 = 0.1 m, C_T = 0.88, Dsp = 1.0
ESPERADO_VIENTO = {
    "iqr_removidos": 0,              # límites 3.2438 y 12.5204 m/s
    "v_media": 7.95259,
    "rho": 1.16506,
    "k": 4.9077,
    "c": 8.67071,
    "P_teorica": 292.98,             # W/m2
    "P_real": 338.00,                # W/m2 (con rho horario)
    "Fe": 1.15366,
    "v_cubica": 8.3407,
    "IT": 0.23119,
    "PD_weibull": 339.80,
    "PD_rayleigh": 559.56,
    "dv": 0.39763,
    "kw": 0.072382,
    "deficit_5D": 0.21995,
    "deficit_10D": 0.10910,
    "Dw_5D_sobre_D": 1.72382,
    "factor_log_50_a_100m": 1.11154, # z0 = 0.1 m
}
# Disposición 2 filas x 2 turbinas, 5D longitudinal y 3D transversal (tolerancia 0.5 %):
ESPERADO_PARQUE = {
    "Cp=Betz": {"E1_MWh": 8274.6, "paralelas": {"deficits": [0, 0, 0.2199, 0.2199], "E_MWh": 25426.3, "FP": 0.48376, "perdidas": 0.23180},
                "tresbolillo": {"deficits": [0, 0, 0, 0], "E_MWh": 33098.4, "FP": 0.62973, "perdidas": 0.0}},
    "Cp=0.45": {"E1_MWh": 6800.1, "paralelas": {"E_MWh": 20357.5, "FP": 0.38732, "perdidas": 0.25158},
                "tresbolillo": {"E_MWh": 27200.5, "FP": 0.51751, "perdidas": 0.0}},
}
```

Con 18 horas de datos estos valores sirven solo para verificar el código, no para caracterizar el sitio: un análisis real requiere al menos un año.

### 11.3. Pruebas de validación de entradas

- Cp > 16/27 → `ValueError`.
- Punto fuera del rango de coordenadas del NetCDF → error con ambos rangos (caso: longitudes positivas por error de signo).
- Celda seleccionada a más de 1,5 celdas del punto → advertencia.
- |Σp_i − 1| > 0,01 tras 6 reducciones de Δv → error.
- z_med ≠ z_h → la serie se extrapola y se reporta el factor ln(z_h/z₀)/ln(z_med/z₀).
- Datos de 10 minutos → promedios horarios con media vectorial de la dirección (350° y 10° → 0°).

---

## 12. Referencias metodológicas

- Alcérreca-Huerta, J. C., et al. (2019). Energy yield assessment from ocean currents in the insular shelf of Cozumel Island. *Journal of Marine Science and Engineering, 7*(5), 147. https://doi.org/10.3390/jmse7050147
- Ben Elghali, S. E., Benbouzid, M. E. H., Ahmed-Ali, T., & Charpentier, J. F. (2010). High-order sliding mode control of a marine current turbine driven doubly-fed induction generator. *IEEE Journal of Oceanic Engineering, 35*(2), 402–411. https://doi.org/10.1109/JOE.2010.2040402
- E.U. Copernicus Marine Service Information. (s. f.). *Global ocean physics reanalysis (GLOBAL_MULTIYEAR_PHY_001_030)*. https://doi.org/10.48670/moi-00021
- Lellouche, J.-M., et al. (2021). The Copernicus global 1/12° oceanic and sea ice GLORYS12 reanalysis. *Frontiers in Earth Science, 9*, 698876. https://doi.org/10.3389/feart.2021.698876
- Pulido Castro, A. (2021). *Modelamiento de los efectos de estela en un parque eólico con fin de predicción y optimización de energía* [Tesis de maestría, Universidad de los Andes].
- Shakoor, R., Hassan, M. Y., Raheem, A., & Wu, Y.-K. (2016). Wake effect modeling: A review of wind farm layout optimization using Jensen's model. *Renewable and Sustainable Energy Reviews, 58*, 1048–1059. https://doi.org/10.1016/j.rser.2015.12.229
