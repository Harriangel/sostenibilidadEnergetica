# Plataforma de diseño de centrales de energía renovable

Plataforma en Python para el **diseño de prefactibilidad** de centrales de energía renovable, con un módulo por tecnología. Cada módulo estima el recurso y la energía anual, dimensiona los componentes principales y calcula indicadores económicos comparables entre tecnologías.

El proyecto empezó como un aplicativo para el caudal de diseño de una pequeña central hidroeléctrica (versiones 1.0.0 a 3.0.0, ver `CHANGELOG.md`). Desde la versión 4.0.0 el cálculo vive en el paquete `energias/` y la interfaz es una aplicación Streamlit multipágina.

## Módulos disponibles

| Tecnología | Módulo | Qué calcula |
|---|---|---|
| Hidráulica (pequeña central) | `energias/hidraulica/` | Caudal de equipamiento (Qe) de energía máxima, canal de derivación, diámetro económico y altura neta de la tubería forzada, y selección y diseño de la turbina (Pelton, Francis, Kaplan) |
| Mareomotriz | `energias/mar/` | Pasos de agua al año, energía potencial y útil anual, y LCOE por valor presente con escenarios y sensibilidad |
| Solar (recurso común) | `energias/solar/recursoSolar.py` | Lectura del TMY de NSRDB, posición del sol, irradiancia en un plano inclinado e inclinación óptima |
| Solar térmica | `energias/solar/termica/` | Demanda de ACS y dimensionamiento de colectores por F-Chart (Klein o la correlación del informe del curso) |
| Solar fotovoltaica | `energias/solar/fotovoltaica/` | Energía útil, rendimiento específico y factor de planta por horas solares pico |
| Eólica (en tierra) | `energias/eolica/` | Recurso a la altura del buje (densidad, extrapolación, Weibull, rosa, perfil horario), energía de una turbina y parque con estela de Jensen |
| Corrientes marinas | `energias/mar/corrientes.py` | Recurso de un punto con el reanálisis de Copernicus Marine (NetCDF), climatología, rosa y energía de una turbina de corriente |
| Común | `energias/comun/` | Indicadores económicos (valor presente, factor de recuperación de capital, LCOE), unidades de potencia y energía (W/kW/MW/GW, J↔Wh), utilidades de gráficas (guardado en png y svg, bytes, formatos de eje) y el recurso cinético compartido por el viento y las corrientes (`recursoCinetico.py`, `graficadorRecursoCinetico.py`) |

La hoja de ruta de las demás tecnologías está en `docs/contextoProyecto.md`.

## Estructura del proyecto

```
<repositorio>/
├── pyproject.toml          Paquete instalable (pip install -e .) y configuración de pytest
├── requirements.txt        polars, matplotlib, numpy, streamlit, pytest, xarray, netCDF4
├── energias/               Paquete de cálculo (no importa Streamlit)
│   ├── comun/
│   │   ├── economia.py     IndicadoresEconomicos: valor presente, CRF y LCOE
│   │   ├── unidades.py     Unidades: factores de potencia y energía, J↔Wh
│   │   ├── graficos.py     Graficos: guardado de figuras, bytes y formatos de eje
│   │   ├── recursoCinetico.py            Estadísticos, Weibull, discretización, turbina y energía (viento y agua)
│   │   └── graficadorRecursoCinetico.py  Figuras del viento y de las corrientes (sección 9 de la metodología)
│   ├── eolica/
│   │   ├── lectorViento.py           LectorNasaPower y LectorEstacion
│   │   ├── estela.py                 ModeloJensen, DisposicionParque y ParqueEolico
│   │   └── analisisEolico.py         AnalisisEolico: clase principal de la eólica
│   ├── mar/
│   │   ├── mareomotriz.py            CentralMareomotriz: energía anual, LCOE, escenarios y sensibilidad
│   │   ├── graficadorMareomotriz.py  GraficadorMareomotriz (figuras de la mareomotriz)
│   │   └── corrientes.py             LectorCopernicus y AnalisisCorrientes
│   ├── solar/
│   │   ├── recursoSolar.py           LectorTmy, PosicionSolar y RecursoSolar (irradiancia inclinada)
│   │   ├── graficadorSolar.py        GraficadorSolar (figuras del módulo solar)
│   │   ├── termica/fChartAcs.py      SistemaFChart: ACS por F-Chart
│   │   └── fotovoltaica/horasSolaresPico.py   SistemaFotovoltaicoHsp: horas solares pico
│   └── hidraulica/
│       ├── analisisCaudalDiseno.py   AnalisisCaudalDiseno: clase principal del caudal de equipamiento
│       ├── lectorDatos.py            LectorDatos
│       ├── procesadorCaudales.py     ProcesadorCaudales
│       ├── calculadoraPotencia.py    CalculadoraPotencia
│       ├── disenoCanal.py            DisenoCanal (canal de derivación)
│       ├── disenoTuberiaForzada.py   DisenoTuberiaForzada (diámetro económico)
│       └── graficador.py             Graficador (figuras de la hidráulica)
├── interfaz/
│   ├── app.py              Página de inicio
│   └── pages/
│       ├── 1_Hidraulica.py   Hidráulica: caudal de equipamiento, canal, tubería y turbina
│       ├── 2_Mareomotriz.py  Mareomotriz: energía anual y LCOE
│       ├── 3_SolarTermica.py Solar térmica: recurso solar y ACS por F-Chart
│       ├── 4_Fotovoltaica.py Solar fotovoltaica: horas solares pico
│       ├── 5_Eolica.py       Eólica en tierra: recurso, turbina y parque
│       └── 6_CorrientesMarinas.py  Corrientes marinas: recurso y turbina de corriente
├── scripts/
│   ├── ejecutarHidraulica.py    Ejecución por consola de la hidráulica
│   ├── ejecutarTurbinas.py      Ejecución por consola del diseño de turbinas
│   ├── ejecutarMareomotriz.py   Ejecución por consola de la mareomotriz
│   ├── ejecutarSolarTermica.py  Ejecución por consola de la solar térmica
│   ├── ejecutarFotovoltaica.py  Ejecución por consola de la fotovoltaica
│   ├── ejecutarEolica.py        Ejecución por consola de la eólica
│   └── ejecutarCorrientes.py    Ejecución por consola de las corrientes marinas
├── data/hidraulica/        descargaDhime.csv (IDEAM), SAACP.csv (CONAGUA)
├── data/solar/             tmyCiudadMexico.csv (TMY de NSRDB)
├── data/eolica/            providenciaNasaPower2025.csv (NASA POWER horario, 50 m)
├── data/mar/               cozumelGlorys12v1Diario1993a2025.nc (Copernicus Marine, GLORYS12V1)
├── outputs/<tecnologia>/   Resultados (se crea al ejecutar; no se versiona)
├── tests/                  Pruebas pytest (regresión, módulos comunes e interfaz)
└── docs/                   Contexto del proyecto y especificaciones con sus Excel
```

## Instalación

Desde la carpeta raíz del repositorio, en PowerShell (Windows, Python 3.13):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

`pip install -e .` instala el paquete `energias` en modo editable: los cambios en el código se usan sin reinstalar, y los scripts, la interfaz y las pruebas lo importan con `from energias.<tecnologia>.<modulo> import <Clase>`. Las corrientes marinas leen NetCDF con xarray y netCDF4, incluidos en `requirements.txt` (o con `python -m pip install -e .[mar]`).

## Ejecución

### Consola

```powershell
python scripts\ejecutarHidraulica.py
python scripts\ejecutarTurbinas.py
python scripts\ejecutarMareomotriz.py
python scripts\ejecutarSolarTermica.py
python scripts\ejecutarFotovoltaica.py
python scripts\ejecutarEolica.py
python scripts\ejecutarCorrientes.py
```

Los parámetros se editan al inicio de cada script. **Hidráulica:** Con los valores por defecto (CONAGUA, H = 150 m, Francis, η total = 0,88) imprime `Energía anual máxima: 1,516,526,226.3 kWh/año con Qe = 238.79 m³/s` y guarda los resultados en `outputs/hidraulica/`. **Turbinas:** reproduce los casos del libro de turbinas (Pelton, Pelton_V2, Francis y Kaplan de Aschach) y guarda las gráficas en `outputs/hidraulica/turbinas/`. **Mareomotriz:** con los valores por defecto (los del Excel de origen) imprime las salidas de la especificación, entre ellas `K21 Energía eléctrica anual kWh/año 22,911,539.81` y `K30 LCOE del caso base EUR/kWh 0.0739476`, y guarda la tabla de escenarios, el barrido de sensibilidad y sus gráficas en `outputs/mareomotriz/`. **Solar térmica:** con el TMY de Ciudad de México y la inclinación óptima (19°) dimensiona el ACS del hotel con Klein (22,91 m², 12 colectores, F = 0,699). **Fotovoltaica:** con los valores por defecto reproduce el Excel (7.280,46 kWh/año y factor de planta de 16,62 %). Ambos guardan sus resultados en `outputs/solar/`. **Eólica:** Providencia (NASA POWER a 50 m) con la GW 82/1500 a 100 m (Cp = 0,45): v̄ = 8,85 m/s en el buje, k = 3,95, 8.331,6 MWh/año por turbina y un parque de 2 × 2 en filas paralelas y en tresbolillo; resultados en `outputs/eolica/`. **Corrientes:** piloto de Cozumel (D = 3 m, Cp = 0,35): k = 5,69, 9,526 MWh/año, factor de planta 25,4 % y dirección media hacia 41,9°; resultados en `outputs/mar/`.

### Interfaz web (Streamlit)

```powershell
python -m streamlit run interfaz\app.py
```

Se abre el navegador en `http://localhost:8501`. La página de inicio describe la plataforma y las tecnologías disponibles; cada tecnología tiene su página en la barra lateral. La primera vez Streamlit puede pedir un correo en la consola; se puede dejar vacío y pulsar Enter. Para cerrar la interfaz, `Ctrl + C` en la consola.

La página **Hidráulica** tiene cuatro pestañas: **1. Caudal de equipamiento**, **2. Canal de derivación**, **3. Tubería forzada** (con la pérdida por fricción y la altura neta) y **4. Turbina** (selección por velocidad específica y diseño de la Pelton, la Kaplan o la Francis). Las pestañas 2 y 3 usan como caudal de diseño el caudal de equipamiento (Qe) de energía máxima del módulo 1, por lo que este debe calcularse primero; la 4 puede usar el Qe y la altura neta, o valores manuales.

En la barra lateral se elige la fuente (IDEAM o CONAGUA), el archivo (de la carpeta `data/hidraulica` o subiendo uno) y los parámetros del cálculo; el botón **Calcular** muestra las métricas principales, las gráficas y las tablas. Cada gráfica y tabla tiene su botón de descarga (PNG, SVG o CSV), y el botón **Guardar resultados en la carpeta outputs** exporta todo a `outputs/hidraulica/`, igual que la ejecución por consola.

La página **Mareomotriz** recalcula al cambiar cualquier entrada de la barra lateral (marea, turbina, constantes físicas, economía, número de turbinas, disponibilidad, moneda y unidades). Muestra las métricas principales y cuatro pestañas: tablas de pasos, energía, valor presente y escenarios; gráficas del LCOE por escenario y de sensibilidad; fórmulas; y supuestos del modelo. Tablas y gráficas se descargan en CSV, PNG y SVG.

La página **Solar térmica** usa un TMY de `data/solar` o uno subido, la inclinación óptima o una manual, la demanda de ACS, el colector y la correlación del F-Chart. Muestra las métricas y cuatro pestañas: recurso solar (barrido de inclinación, radiación mensual, perfiles horarios y radiación diaria), F-Chart (energía mensual, fracción frente al área, casos y demanda), fórmulas y supuestos.

La página **Eólica** usa una serie de `data/eolica` o subida (NASA POWER o estación en CSV), el sitio (altura del buje, rugosidad de la tabla de terrenos, filtro IQR y presión y temperatura fijas si la serie no las trae), la turbina y el parque. Muestra las métricas y cinco pestañas: recurso (serie, estadísticos, distribución, rosa y perfil horario), energía (por intervalo, validación cruzada y discretización), parque (filas paralelas y tresbolillo con la estela de Jensen), fórmulas y supuestos.

La página **Corrientes marinas** usa uno o más NetCDF de Copernicus Marine de `data/mar` o subidos, el punto, la profundidad del eje y la turbina (por defecto, la del piloto de Cozumel). Muestra las métricas y cuatro pestañas: recurso (serie, climatología mensual, estadísticos, distribución y rosa), energía, fórmulas y supuestos con las limitaciones del reanálisis.

La página **Fotovoltaica** toma la radiación de NASA POWER (caso del Excel), del TMY en el plano inclinado o de 12 valores ingresados, y calcula la energía útil con la potencia, las pérdidas y la eficiencia del inversor.

### Pruebas

```powershell
python -m pytest
```

Las pruebas reproducen los resultados de referencia de la hidráulica (`docs/contextoAplicativo.md`, sección 7) los valores del Excel de la mareomotriz y de la fotovoltaica, los del F-Chart y el recurso solar de sus especificaciones (tolerancia relativa 1e-9) y los de Escuintla, Cozumel y Providencia de la especificación del viento y las corrientes (1e-3; 0,5 % en el parque), prueban los módulos comunes y cargan cada página de la interfaz con `streamlit.testing.v1.AppTest`.

## Salidas

Cada tecnología guarda sus resultados en `outputs/<tecnologia>/`, que se crea al guardar. Los archivos tienen siempre el mismo nombre, así que una nueva ejecución sobrescribe los anteriores. El contenido de `outputs/` no se versiona.

## Eólica y corrientes marinas

Implementan `docs/especificaciones/vientoCorrientes/` (la metodología y su adaptación, con las correcciones A a J). El viento y el agua de mar comparten el cálculo de `energias/comun/recursoCinetico.py`; cambian la lectura de los datos, la densidad del fluido y las gráficas propias de cada uno.

- **Preprocesamiento:** filtro IQR (opcional en el agua), densidad del aire ρ = 1000·P/[287,05·(T + 273,15)] por hora o constante si la serie no trae P y T, y extrapolación al buje con el perfil logarítmico ln(z_h/z₀)/ln(z_med/z₀).
- **Estadísticos:** media, σ, intensidad de turbulencia, percentiles, densidades de potencia teórica y real, factor de energía Fe y velocidad cúbica media v̄·Fe^(1/3).
- **Weibull:** k por máxima verosimilitud (Newton con resguardo de bisección, sin scipy) y c = v̄/Γ(1 + 1/k); Rayleigh como referencia y estadístico KS.
- **Energía:** discretización con Δv = 5 % de la media hasta el percentil 99,999, curva P(v) = min(½ρACp v³, P_nom) con arranque y corte, E = D·8760·Σ P(v_i)·p_i, factor de planta y validación con la serie (aviso si difieren más de 2 %).
- **Parque:** estela de Jensen con k_w = 0,5/ln(z_h/z₀), fracción del rotor dentro de la estela y suma cuadrática de déficits, en filas paralelas o tresbolillo (5D × 3D por defecto).
- **Corrientes:** velocidad y dirección hacia la que fluye a partir de uo y vo; dirección del vector medio; rosa de 16 sectores; climatología mensual (media y percentiles 10 y 90).

Valores de referencia: Escuintla (18 horas de prueba de la universidad): v̄ = 7,95 m/s, k = 4,91, E = 8.274,4 MWh/año con Betz; Cozumel: E = 9,526 MWh/año; Providencia: k = 3,95 y c = 8,79 m/s a 50 m.

## Módulo solar

Implementa las especificaciones de `docs/especificaciones/solar/`, construidas con los scripts y documentos de los cursos de energía solar de la maestría. Comparte el recurso solar entre la solar térmica y la fotovoltaica.

### Recurso solar (`energias/solar/recursoSolar.py`)

- **`LectorTmy`:** lee un TMY horario de NSRDB (8760 registros a las hh:30, hora estándar local) y sus metadatos.
- **`PosicionSolar`:** cenit y acimut del sol (Spencer; Duffie y Beckman) a la hora de cada registro.
- **`RecursoSolar`:** irradiancia en el plano inclinado con el modelo isotrópico (Gbi, Gdi, Gri y GTI), radiación anual, barrido de inclinación e inclinación óptima, radiación diaria y mensual (`HTdia`, `HTmes`, `Tamb`) y perfiles horarios.

Con el TMY de Ciudad de México (`data/solar/tmyCiudadMexico.csv`) la inclinación óptima es **19°**, con **2.287,66 kWh/m²·año** orientado al sur.

```
cos θ = cos θz cos β + sen θz sen β cos(γs − γp)
Gbi = DNI · max(cos θ, 0)     Gdi = DHI · (1 + cos β)/2     Gri = GHI · ρ · (1 − cos β)/2     GTI = Gbi + Gdi + Gri
```

### Solar térmica: ACS por F-Chart (`energias/solar/termica/fChartAcs.py`)

`SistemaFChart` calcula la demanda de ACS, el área inicial, los parámetros D1 y D2, la fracción solar mensual y anual, los casos representativo, subdimensionado y sobredimensionado, el área de captación que deja la fracción anual en el rango objetivo y el número de colectores.

| Correlación | Uso | Caso del hotel (Tabla 2 del informe) |
|---|---|---|
| Klein, Beckman y Duffie con corrección para ACS | Por defecto (`correlacion="klein"`) | 22,99 m², 12 colectores, F = 0,699 |
| Exponencial del informe del curso | Alternativa (`correlacion="informe"`), reproduce el informe | 17,59 m², 9 colectores, F = 0,700 |

```
D1 = η0 · HT · Ac / Qm          D2 = a1 · Δt · Ac · ΔT / Qm
Klein: f = 1,029 D1 − 0,065 D2 − 0,245 D1² + 0,0018 D2² + 0,0215 D1³,  ΔT = 11,6 + 1,18 Tw + 3,86 Tred − 2,32 Tamb
```

Parámetros principales (por defecto, el hotel del informe): 30 habitaciones, 2 personas por habitación, 50 L/persona·día de 15 a 45 °C, colectores de 2 m² con η0 = 0,75 y a1 = 4,5 W/m²·K, fracción objetivo de 0,6 a 0,7 y eficiencia del sistema 0,45 para el área inicial. El clima mensual se toma de `RecursoSolar.radiacionMensual(inclinacion)`.

### Solar fotovoltaica por horas solares pico (`energias/solar/fotovoltaica/horasSolaresPico.py`)

`SistemaFotovoltaicoHsp` calcula Em = H · días · Pnom · (1 − L) · ηinv, la energía anual, el rendimiento específico, el promedio diario y el factor de planta. Por defecto reproduce la hoja «Energía útil» del Excel del curso (GHI de NASA POWER para Bogotá, 5 kWp y 14 % de pérdidas): **7.280,46 kWh/año**, 1.456,09 kWh/kWp·año y factor de planta de **16,62 %**. Con `desdeRecursoSolar(recurso, inclinacion)` usa la radiación en el plano del panel calculada con el TMY. La eficiencia del inversor (1,0 por defecto) y la unidad de energía (kWh, MWh o GWh) son parámetros.

### Gráficas y salidas

`GraficadorSolar` dibuja el barrido de inclinación, la radiación mensual con la temperatura, los perfiles horarios, la radiación diaria, la energía solar y auxiliar del F-Chart con la fracción mensual, la fracción anual frente al área y la energía fotovoltaica mensual. Los scripts guardan en `outputs/solar/` las tablas (`radiacionMensualPlano.csv`, `barridoInclinacion.csv`, `fChartCasos.csv`, `fChartMensual.csv`, `fotovoltaicaMensual.csv`) y las gráficas en png y svg.

### Pendiente

- Calentamiento de albercas y concentradores: falta confirmar las fuentes de sus constantes (ver `docs/especificaciones/solar/README.md`).
- Lector de los archivos de PVWatts y LCOE de la fotovoltaica.

## Módulo mareomotriz

Estima, para una central de una o varias turbinas iguales, la energía eléctrica anual a partir de la energía potencial del agua que pasa por las turbinas en cada ciclo de marea, y el costo nivelado de la energía (LCOE) por valor presente con dos escenarios de sensibilidad. Implementa `docs/especificaciones/mar/Calculo_mareomotriz_LCOE.md` (secciones 3.1 a 3.4), cuyo Excel está en la misma carpeta, y reproduce sus valores con tolerancia relativa 1e-9.

### Uso desde Python

```python
from energias.mar.mareomotriz import CentralMareomotriz

central = CentralMareomotriz(tipoMarea="Semidiurna", direccion="Bidireccional", numeroTurbinas=1)
resultados = central.calcular()
resultados["energiaUtil_kWh"]                 # 22,911,539.81 kWh/año
resultados["lcoeBase_porKWh"]                 # 0.0739476 EUR/kWh
resultados["dfEscenarios"]                    # tabla polars de escenarios
central.barridoSensibilidad("tasaDescuento")  # LCOE frente a la tasa
```

### Fórmulas

```
Tciclo      = Tlunar / c              c = 1 (diurna) o 2 (semidiurna)            [h/ciclo]
ciclos/año  = Tsolar / Tciclo · d                                                [ciclos/año]
n           = ciclos/año · k          k = 1 (unidireccional) o 2 (bidireccional) [pasos/año por turbina]
Ep          = n · ½ · m · g · h · Nt                                             [J/año]
Ep [kWh]    = Ep [J] / 3,6·10⁶
Eu          = η · D · Ep                                                         [kWh/año]
FVP         = [1 − (1+r)^(−VU)] / r   (VU si r = 0)        CRF = 1 / FVP
LCOE        = (CAPEX·Nt + OPEX·Nt·FVP) / (Eu · FVP)                              [moneda/kWh]
Escenario A: CAPEX × 1,15        Escenario B: Eu × 0,90
```

### Parámetros (`CentralMareomotriz` y `scripts/ejecutarMareomotriz.py`)

| Parámetro | Descripción | Valor por defecto |
|---|---|---|
| `tipoMarea` | `Diurna` o `Semidiurna` (sin distinguir mayúsculas ni tildes) | Semidiurna |
| `direccion` | `Unidireccional` o `Bidireccional` (sin distinguir mayúsculas ni tildes) | Bidireccional |
| `tipoTurbina` | Texto descriptivo; no interviene en el cálculo | Eje horizontal |
| `duracionDiaLunar`, `duracionDiaSolar` | Horas | 24,8 y 24 |
| `diasAnio` | Días de operación al año | 365 |
| `masaAgua` | Masa de agua por ciclo y turbina m (kg) | 8,7 × 10⁹ |
| `gravedad` | g (m/s²) | 9,81 |
| `desnivel` | Desnivel efectivo medio h (m) | 3,6 |
| `eficiencia` | Rendimiento global η, en (0, 1] | 0,38 |
| `vidaUtil` | Vida útil VU (años, > 0) | 25 |
| `tasaDescuento` | Tasa r (fracción, ≥ 0) | 0,07 |
| `capex` | Inversión en el año 0 (moneda por turbina) | 14.500.000 |
| `opex` | Operación y mantenimiento (moneda por turbina y año) | 450.000 |
| `factorCapexEscenarioA`, `factorEnergiaEscenarioB` | Factores de los escenarios A y B | 1,15 y 0,90 |
| `numeroTurbinas` | Entero ≥ 1; multiplica energía, CAPEX y OPEX (el LCOE no cambia) | 1 |
| `disponibilidad` | Fracción del año en operación, en (0, 1]; multiplica la energía útil | 1,0 |
| `moneda` | Etiqueta de la moneda (no se convierte) | EUR |

Las entradas inválidas (tipo de marea o dirección desconocidos, eficiencia o disponibilidad fuera de (0, 1], masa o desnivel no positivos, vida útil ≤ 0, tasa < 0) lanzan `ValueError`.

### Salidas

- Pasos por turbina: duración del ciclo, ciclos por día y por año, pasos por año.
- Energía de la central: por paso (J), potencial anual (J y kWh), útil anual (kWh, MWh y GWh) y potencia media (MW).
- Economía: CAPEX y OPEX totales, FVP, CRF, valor presente del OPEX, de los costos y de la energía, y LCOE de los tres escenarios en moneda/kWh (y el base en moneda/MWh), con su variación frente al caso base.
- `dfEscenarios`: tabla polars con `Escenario`, `Cambio`, `ValorPresenteCostos_<moneda>`, `ValorPresenteEnergia_kWh`, `LCOE_<moneda>_por_kWh`, `LCOE_<moneda>_por_MWh` y `VariacionFrenteBase_pct`.
- `barridoSensibilidad(parametro)`: LCOE base frente a la tasa de descuento, la eficiencia, el desnivel o el CAPEX.

En `outputs/mareomotriz/` se guardan `escenariosLcoe.csv`, `sensibilidadLcoe_<parametro>.csv` y las gráficas `lcoeEscenarios` y `sensibilidadLcoe_<parametro>` (png y svg); desde la interfaz también `pasosYEnergia.csv` y `valorPresente.csv`.

### Supuestos y diferencias con el Excel

- Masa, desnivel y rendimiento constantes en todos los ciclos; flujos constantes al final de cada año, sin inflación, impuestos, degradación ni reposición; CAPEX íntegro en el año 0.
- No se implementan las fórmulas de K31, K36 y K41 del Excel: anualizan el CAPEX solo con la tasa y subestiman el LCOE.
- Las leyendas del Excel tienen erratas: el LCOE está en moneda/kWh (no €/MWh) y el CAPEX en moneda por turbina (no €/año).

## Módulo hidráulico

Analiza la serie histórica de caudales medios diarios de una estación hidrológica para construir la curva de caudal clasificado promedio y determinar el caudal de equipamiento que maximiza la energía anual de una potencial pequeña central hidroeléctrica. Con ese Qe como caudal de diseño, dimensiona el canal de derivación y el diámetro económico de la tubería forzada.

### Fuentes de datos

| | IDEAM (Colombia, DHIME) | CONAGUA (México) |
|---|---|---|
| Archivo por defecto | `descargaDhime.csv` | `SAACP.csv` |
| Metadatos antes del encabezado | No | Sí (estación, clave, estado, municipio) |
| Columna de caudal | `Valor` | `Gasto en Rio(m3/s)` |
| Formato de `Fecha` | `AAAA-MM-DD HH:MM` | `AAAA-MM-DD` |
| Otras columnas | Estación, variable, unidad, nivel de aprobación | Estación, `Nivel(m)` |
| Días sin caudal | No aparecen | Aparecen con nivel y gasto vacío (se descartan y se tratan como faltantes) |

El lector busca la línea del encabezado, por lo que acepta cualquier cantidad de líneas de metadatos, y lee el archivo en UTF-8 (con respaldo en latin-1). Para otro archivo de la misma fuente, indica su nombre en `nombreArchivo`.

### Flujo de trabajo (pipeline)

1. Lee el archivo de la carpeta `data/hidraulica` según la fuente elegida (IDEAM o CONAGUA).
2. Extrae `Fecha` (date) y `Valor` (float). `Valor` pasa a llamarse `Caudal`.
3. Agrega las columnas `Ano`, `Mes` y `Dia`.
4. Asigna cada fecha a un periodo anual de octubre a septiembre. El periodo se identifica con el año en que inicia (periodo 2000 = 1° de octubre de 2000 a 30 de septiembre de 2001). Se conservan solo los periodos con al menos `minDiasPorPeriodo` días con dato (300 por defecto).
5. Numera los días de 1 a 365 (`NumDia`; 1° de octubre = 1, 30 de septiembre = 365). Se incluyen las filas de las fechas faltantes, que quedan con `Caudal` nulo.
6. Gráfica de `NumDia` vs `Caudal` con una línea por periodo.
7. Crea `CaudalClasificado`: dentro de cada periodo ordena los caudales de mayor a menor sin modificar la numeración de los días (los días sin dato quedan al final).
8. Calcula `CaudalClasificadoPromedio`: promedio de `CaudalClasificado` de todos los periodos para cada `NumDia` (los nulos no se tienen en cuenta).
9. Gráfica de `NumDia` vs `CaudalClasificado` con todos los periodos y la línea promedio (punteada).
10. Exporta `NumDia` y `CaudalClasificadoPromedio`.
11. Calcula la energía anual para cada caudal de equipamiento (ver más abajo), la grafica contra `Qe`, identifica el `Qe` de energía máxima y grafica la energía generada cada día con ese `Qe` sobre la curva de caudal clasificado promedio.

#### Consideraciones sobre los datos

- El 29 de febrero se descarta para que todos los periodos tengan 365 días.
- Los periodos con menos de `minDiasPorPeriodo` días con dato se excluyen; en los demás, los días faltantes se completan con caudal nulo. Como esos días quedan al final de la clasificación, las posiciones altas de la curva promedio (caudales bajos) se calculan con menos periodos que las posiciones bajas, y en la última posición pueden aportar muy pocos. Al ejecutar, el programa imprime la cobertura de cada periodo.

### Potencia y energía generada

Para cada caudal de equipamiento `Qe` se aplica, fila por fila sobre `CaudalClasificadoPromedio`:

- Caudal mínimo técnico: `Qmt = Qe * K`
- Caudal utilizado `Qi`: el caudal clasificado limitado hacia arriba por `Qe`; si es inferior a `Qmt`, vale cero.
- Potencia (W): `Pc = η * ρ * g * Qi * H`, donde `η = ηg * ηG` o la eficiencia total indicada directamente (`eficienciaTotal`).
- Energía diaria (Wh-día): `Pc * 24`
- Energía anual (Wh-año): suma de la energía diaria de las 365 filas.

`Qe` varía desde el mínimo hasta el máximo del caudal clasificado promedio. El paso se define automáticamente según ese caudal máximo (parámetro `pasoQe` en `None`):

| Caudal máximo del clasificado promedio (m³/s) | Paso de Qe (m³/s) |
|---|---|
| menor a 25 | 0.1 |
| menor a 100 | 1 |
| menor a 1000 | 10 |
| menor a 2000 | 50 |
| 2000 o más | 50 |

Si se indica un valor en `pasoQe`, se usa ese paso sin importar el caudal.

#### Parámetros (se editan en `scripts/ejecutarHidraulica.py`)

| Parámetro | Descripción | Valor por defecto |
|---|---|---|
| `fuente` | Fuente del archivo: `IDEAM` o `CONAGUA` | IDEAM |
| `nombreArchivo` | Archivo en `data/hidraulica/`; con `None` se usa el de la fuente | None |
| `minDiasPorPeriodo` | Días con dato mínimos para incluir un periodo | 300 |
| `saltoNeto` | Salto neto H (m) | 10 |
| `tipoTurbina` | Pelton, Ossberger (Michell-Banki), Kaplan, Semikaplan, Francis o Hélice | Kaplan |
| `unidadEnergia` | `W`, `kW`, `MW` o `GW` (energía en Wh, kWh, MWh o GWh) | kW |
| `densidadAgua` | Densidad del agua ρ (kg/m³) | 1000 |
| `gravedad` | Aceleración de la gravedad g (m/s²) | 9.8 |
| `eficienciaTurbina` | ηg (se ignora si se indica `eficienciaTotal`) | 0.85 |
| `eficienciaGenerador` | ηG (se ignora si se indica `eficienciaTotal`) | 0.95 |
| `eficienciaTotal` | Eficiencia total ηg*ηG; con `None` se usa el producto de las dos | None |
| `pasoQe` | Incremento entre caudales de equipamiento (m³/s); `None` es automático | None |

Factor K por tipo de turbina:

| Turbina | K |
|---|---|
| Pelton | 0.10 |
| Ossberger (Michell-Banki) | 0.15 |
| Kaplan | 0.22 |
| Semikaplan | 0.35 |
| Francis | 0.35 |
| Hélice | 0.65 |

### Canal de derivación

Canal de sección trapezoidal con la ecuación de Chezy-Manning (`energias/hidraulica/disenoCanal.py`). Los lados de la sección se llaman **x** (ancho superior), **y** (ancho de la base), **z** (profundidad del agua) y **w** (lado inclinado); la letra **A** se usa solo para el área.

Dos modos de cálculo:
- **Dimensionar para el caudal de diseño:** con el ancho de la base `y`, el talud (proyección horizontal / altura), la pendiente y el coeficiente de Manning, se calcula la profundidad normal `z` que conduce el caudal de diseño (resolviendo Manning por bisección).
- **Verificar una sección dada:** con `x`, `y` y `z` se calcula la capacidad `Q` (el cálculo de la Hoja 1 del Excel de origen) y se compara con el caudal de diseño.

La pendiente se define por las cotas aguas arriba y aguas abajo y la longitud, o directamente. El coeficiente de Manning se elige entre concreto sin pulir (0,014), canal excavado (0,025) u otro valor.

Fórmulas:

```
s  = (cota aguas arriba - cota aguas abajo) / L
w  = sqrt(z² + ((x - y)/2)²)        A = (x + y)/2 · z
Pm = 2w + y                          Rh = A / Pm
Q  = Rh^(2/3) · A · s^(1/2) / n      v = Q / A
Fr = v / sqrt(g · A / x)
```

**Número de Froude (Fr):** compara la velocidad del agua con la velocidad con que viaja una pequeña onda en su superficie. Con Fr < 1 el flujo es subcrítico (lento y profundo, estable; es el régimen habitual de un canal de derivación); con Fr > 1 es supercrítico (rápido y somero; puede erosionar y formar resaltos hidráulicos). Cerca de 1 el flujo es inestable, por lo que como regla práctica se evitan valores aproximadamente entre 0,8 y 1,2.

### Tubería forzada

Diámetro económico de la tubería forzada (`energias/hidraulica/disenoTuberiaForzada.py`). El caudal de diseño es el Qe del módulo 1.

**Iteración:** en cada paso se calculan, con el diámetro del paso anterior, la velocidad `v = 4Q/(πD²)`, el número de Reynolds, la rugosidad relativa, el factor de fricción `f` y el costo por metro `c`, y con ellos un nuevo diámetro. Se repite hasta que el error relativo entre dos diámetros consecutivos sea menor o igual que la tolerancia (5 % por defecto). El diámetro inicial es el que da la velocidad inicial supuesta (2,5 m/s por defecto).

Factor de fricción de Darcy (se elige el método y se comparan ambos al diámetro final):

```
Laminar (Re < 2000):  f = 64 / Re
Colebrook-White:      1/sqrt(f) = -2·log10( εr/3,7 + 2,51/(Re·sqrt(f)) )     (iterativo)
Swamee-Jain:          f = 0,25 / [ log10( εr/3,7 + 5,74/Re^0,9 ) ]²           (explícito)
```

El diagrama de Moody se genera con las curvas de Colebrook-White y marca el punto de operación (Re, f).

Otras fórmulas:

```
Re = ρ·v·D / μ            εr = ε / D
c  = k · (12,16 + 513,5 · D^1,5)       costo por metro (k = tasa de cambio desde USD)
D  = 1,106 · ( f·h·p / (η·a·c) )^0,143 · Q^0,43      diámetro económico
e  = (D + 508) / 400                   espesor, con D y e en mm
```

| Variable | Descripción | Valor por defecto |
|---|---|---|
| ε | Rugosidad absoluta, según el material elegido en la tabla | Hierro galvanizado (0,15 mm) |
| μ | Viscosidad dinámica (Pa·s) | 0,001 |
| ρ | Densidad del agua (la del módulo 1) | 1000 kg/m³ |
| h | Horas de funcionamiento al año | 6000 |
| p | Precio de la energía (moneda/kWh) | 0,27 |
| η | Eficiencia global (por defecto la del módulo 1) | Eficiencia total del módulo 1 |
| a | Factor de amortización | 0,064 |
| Tolerancia | Error relativo para detener la iteración | 5 % |
| Moneda | Código de la moneda; con una distinta de USD se pide la tasa de cambio (unidades de la moneda por 1 USD) | USD |

Tabla de rugosidad absoluta (ε usado en el cálculo, en mm): vidrio y plástico 0; PVC 0,0015; concreto 4,95 (valor medio del rango 0,9 a 9); goma lisa 0,01; tubería de cobre o bronce 0,0015; hierro fundido 0,26; hierro galvanizado 0,15; hierro forjado 0,046; acero inoxidable 0,002; acero comercial 0,045. También se puede ingresar un valor propio.

La correlación del costo de la tubería está en dólares: si se cambia la moneda, el precio de la energía debe ingresarse en esa moneda y la tasa de cambio convierte el costo de la tubería.

Con la longitud L y el salto bruto Hb, la pestaña calcula la pérdida por fricción hf = f·(L/D)·v²/(2g) con el diámetro económico y la altura neta Hn = Hb − hf, que usa la pestaña de la turbina.

### Turbinas

Implementa `docs/especificaciones/hidraulica/turbinas/Diseno_turbinas.md`, el análisis del libro del curso `Diseño_de_una_turbina.xlsx`, y reproduce sus hojas con tolerancia relativa 1e-9.

| Clase | Archivo | Qué calcula |
|---|---|---|
| `DisenoTuberiaForzada.calcularAlturaNeta` | `disenoTuberiaForzada.py` | Pérdida por fricción hf = f·(L/D)·v²/(2g) y altura neta Hn = Hb − hf |
| `VelocidadEspecifica`, `VelocidadSincronica`, `SeleccionTurbina` | `seleccionTurbina.py` | ns = n·√Pe(CV)/H^1,25, Ωs, velocidad sincrónica n = 60·f/p y tipos candidatos por ns, con advertencia si el salto queda fuera del rango del tipo |
| `CurvasDisenoAguera` | `curvasAguera.py` | Curvas digitalizadas del gráfico de Agüera Soriano (2001): rendimiento η*, relaciones de la Francis y de la hélice/Kaplan |
| `TurbinaPelton` | `turbinaPelton.py` | Triángulos de velocidad, pérdidas, altura de Euler y rendimiento hidráulico; rodete por diámetro o por u/v1; chorro por inyector, cucharas, potencia y ns |
| `TurbinaFrancis` | `turbinaFrancis.py` | Problema inverso: altura, caudal, triángulos y ángulos (en grados) a partir de la geometría del rodete |
| `TurbinaKaplan` | `turbinaKaplan.py` | ns, Ωs, caudal y diámetros con los coeficientes del gráfico de Agüera Soriano o dados como entrada |
| `GraficadorTurbinas` | `graficadorTurbinas.py` | Gráfica de selección por ns, curvas de Agüera con el ns marcado y triángulos de velocidad |

Valores de referencia (hojas del libro):

| Caso | Resultado |
|---|---|
| Tubería de `Pelton_V2` (D = 1,1 m, v = 5 m/s, L = 630 m, ε = 0,2 mm, Hb = 400 m) | f = 0,0136770; hf = 9,99132 m; Hn = 390,0087 m |
| `Pelton` (H = 200 m, n = 600 rpm, D = 0,83 m, kv = 0,97) | β2 = 41,26°; Ht = 161,508 m; ηh = 0,80754 |
| `Pelton_V2` (n = 500 rpm, kv = 0,98, u/v1 = 0,46, η = 0,92) | Pe = 16,708 MW; Dm = 1,5055 m; d = 0,2657 m; 9 cucharas; ηh = 0,883568 |
| `Francis` (D1 = 0,38 m, D2 = 0,26 m, b1 = 0,06 m, b2 = 0,18 m, 186 kW, 950 rpm) | H = 40,467 m; Q = 0,53122 m³/s; α1 = 21,42°; β2 = 15,61°; ns ≈ 148 |
| `Kaplan` de Aschach (H = 17,5 m, 100.000 CV, 68,2 rpm), coeficientes del Excel | ns = 602,54; Q = 455,77 m³/s; De = 8,551 m; Di = 3,420 m |
| Aschach con el gráfico de Agüera Soriano | z = 6; Ca² = 0,2729; η* = 0,9423; De = 8,437 m; Di = 3,375 m |

Decisiones de la especificación: la turbina se selecciona por ns y se advierte si el salto queda fuera del rango del tipo; la Kaplan usa el gráfico de Agüera Soriano (la tabla por salto queda como referencia); la turbina de flujo cruzado se llama «Ossberger (Michell-Banki)»; el tubo de descarga solo se documenta.

La consola `python scripts\ejecutarTurbinas.py` reproduce los casos del libro y guarda las gráficas en `outputs/hidraulica/turbinas/`.

### Resultados (carpeta `outputs/hidraulica`)

Los archivos de salida tienen siempre el mismo nombre, por lo que una nueva ejecución sobrescribe los resultados anteriores.

| Archivo | Contenido |
|---|---|
| `caudalesPorPeriodo.png` / `.svg` | Caudal diario por número de día, todos los periodos |
| `caudalesClasificados.png` / `.svg` | Caudales clasificados por periodo y promedio |
| `caudalClasificadoPromedio.csv` | `NumDia`, `CaudalClasificadoPromedio` |
| `energiaDiariaClasificada.png` / `.svg` | Energía generada por día con el caudal de equipamiento óptimo |
| `energiaAnualVsCaudalEquipamiento.png` / `.svg` | Energía anual vs caudal de equipamiento, con el máximo resaltado |
| `energiaDiariaCaudalOptimo.csv` | `NumDia`, caudal clasificado promedio, caudal utilizado y `EnergiaDiaria_<unidad>h` con el `Qe` óptimo |
| `energiaAnualPorCaudalEquipamiento.csv` | `CaudalEquipamiento`, `CaudalMinimoTecnico` y `EnergiaAnual_<unidad>h` |

Con los botones de guardado de las pestañas 2 y 3 de la interfaz también se exportan `canalDerivacion.csv`, `seccionCanal` (png y svg), `tuberiaForzadaIteraciones.csv`, `tuberiaForzadaMetodosFriccion.csv`, `diagramaMoody` (png y svg) y `convergenciaDiametro` (png y svg).
