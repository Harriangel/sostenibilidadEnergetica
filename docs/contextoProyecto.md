# Contexto del proyecto: plataforma de diseño de centrales de energía renovable

## 1. Visión

El proyecto empezó como un aplicativo para el caudal de diseño de una pequeña central hidroeléctrica (ver `contextoAplicativo.md`). Ahora crece hacia una **plataforma en Python para el diseño de prefactibilidad de centrales de energía renovable**, con un módulo por tecnología.

Cada módulo:
- estima el recurso y la energía anual;
- dimensiona los componentes principales;
- calcula indicadores económicos comparables entre tecnologías, empezando por el LCOE.

Los cálculos de cada tecnología se estudian primero en Excel. Luego se convierten en una especificación en markdown, y de ahí en código probado contra los valores de ese Excel.

## 2. Tecnologías

| Tecnología | Estado del estudio | Estado en el aplicativo |
|---|---|---|
| Hidráulica (pequeña central) | En estudio | Implementada: caudal de equipamiento, canal de derivación, tubería forzada (v3.0.0; en `energias/hidraulica/` desde la v4.0.0); altura neta y turbinas Pelton, Francis y Kaplan (v4.3.0) |
| Mareomotriz | Estudiada; especificación lista | Implementada: energía anual y LCOE con escenarios y sensibilidad (v4.1.0, `energias/mar/`) |
| Solar fotovoltaica | Estudiada | Implementada: energía útil por horas solares pico (v4.2.0, `energias/solar/fotovoltaica/`) |
| Solar térmica | Estudiada | Implementada: recurso solar y ACS por F-Chart (v4.2.0, `energias/solar/`); albercas pendiente |
| Solar de concentración | Estudiada | Pendiente |
| Eólica (en tierra) | Estudiada; especificación lista (`especificaciones/vientoCorrientes/`) | Implementada: recurso, Weibull, energía de la turbina y parque con estela de Jensen (v4.4.0, `energias/eolica/`) |
| Biomasa | Estudiada | Pendiente |
| Corrientes marinas | Estudiada; especificación lista (`especificaciones/vientoCorrientes/`) | Implementada: recurso de Copernicus Marine y energía de una turbina de corriente (v4.4.0, `energias/mar/corrientes.py`) |
| Undimotriz (olas) | Por estudiar | Pendiente |
| Eólica marina (offshore) | Por estudiar | Pendiente |
| Geotermia | Por estudiar | Pendiente |

Las energías del mar (mareomotriz, corrientes marinas, undimotriz) se agrupan en `energias/mar/`. La eólica marina puede ir en `energias/eolica/` reutilizando la eólica en tierra.

## 3. Flujo de trabajo por tecnología

1. **Estudio** (Proyecto de Claude o chat): teoría y cálculos en Excel.
2. **Especificación** (`docs/especificaciones/<tecnologia>/`): un markdown con:
   - entradas con su celda, unidad y valor de ejemplo;
   - fórmulas celda por celda;
   - salidas con sus valores esperados;
   - pruebas de aceptación;
   - observaciones sobre el Excel.

   El Excel se guarda junto al markdown. El modelo de referencia es `docs/especificaciones/mar/Calculo_mareomotriz_LCOE.md`.
3. **Implementación** (Claude Code, en una rama `<tecnologia>`): clases en `energias/<tecnologia>/`, reutilizando `energias/comun/`.
4. **Pruebas** (`tests/`): reproducir los valores del Excel (tolerancia relativa 1e-9 cuando el cálculo es cerrado), más casos borde y validaciones.
5. **Interfaz:** una página de Streamlit por tecnología.
6. **Documentación:** README, `CHANGELOG.md`, este documento y `CLAUDE.md` si cambian las convenciones.
7. **Integración:** fusionar la rama en `main` y etiquetar la versión.

## 4. Arquitectura objetivo (a partir de la v4.0.0)

```
<repositorio>/
├── CLAUDE.md                      convenciones para Claude Code
├── README.md                      instalación, ejecución y módulos disponibles
├── CHANGELOG.md                   historial de versiones
├── pyproject.toml                 paquete instalable (pip install -e .) y configuración de pytest
├── requirements.txt
├── docs/
│   ├── contextoAplicativo.md      módulo hidráulico (historia, decisiones, pendientes)
│   ├── contextoProyecto.md        este documento
│   └── especificaciones/
│       ├── hidraulica/            Excel de canal y tubería; Excel de Colebrook; turbinas/ (diseño de turbinas y gráfico de Agüera)
│       ├── mar/                   especificación y Excel de la mareomotriz
│       ├── solar/                 recurso solar, F-Chart para ACS y fotovoltaica
│       └── vientoCorrientes/      metodología del viento y las corrientes, adaptación y datos de referencia
├── energias/                      paquete de cálculo (sin Streamlit)
│   ├── comun/
│   │   ├── economia.py            valor presente, factor de recuperación de capital, LCOE
│   │   ├── unidades.py            factores W/kW/MW/GW y J↔Wh
│   │   ├── graficos.py            guardado de figuras, conversión a bytes y formatos de eje
│   │   ├── recursoCinetico.py     Weibull, discretización, turbina y energía (viento y agua)
│   │   └── graficadorRecursoCinetico.py
│   ├── eolica/                    lectores de viento, estela de Jensen y AnalisisEolico
│   ├── hidraulica/                lector, procesador, calculadora, canal, tubería, clase principal
│   ├── mar/
│   │   ├── mareomotriz.py
│   │   └── corrientes.py          lector de Copernicus Marine y AnalisisCorrientes
│   └── solar/                     recurso solar común, termica/ y fotovoltaica/
├── interfaz/
│   ├── app.py                     página de inicio
│   └── pages/                     una página por tecnología
├── scripts/                       ejecución por consola de cada tecnología
├── data/<tecnologia>/             datos de entrada
├── outputs/<tecnologia>/          resultados (no se versionan)
└── tests/                         una prueba por módulo
```

Estado: la estructura se implementó en la v4.0.0; `energias/comun/economia.py` y `energias/mar/` llegaron con la mareomotriz (v4.1.0). Convenciones adoptadas al implementarla:
- Script de consola por tecnología: `scripts/ejecutar<Tecnologia>.py` (por ejemplo `ejecutarHidraulica.py`), con los parámetros editables al inicio.
- Página por tecnología: `interfaz/pages/<n>_<Tecnologia>.py` (por ejemplo `1_Hidraulica.py`); el número fija el orden en la barra lateral.
- Las claves de `st.session_state` y de los widgets de cada página llevan el prefijo de la tecnología (`hidraulica_`, `mareomotriz_`, `solarTermica_`, `fotovoltaica_`, `eolica_`, `corrientes_`).
- `outputs/<tecnologia>/` se crea al guardar resultados; en el repositorio solo se versiona `outputs/.gitkeep`.

Principios:
- **Cálculo separado de la presentación.** `energias/` no importa Streamlit, y las gráficas usan la API `Figure` de matplotlib. Así el cálculo se usa desde la consola, la interfaz y las pruebas.
- **Lo común, una sola vez.** El LCOE, el valor presente, las unidades y el guardado de figuras viven en `energias/comun/` y los reutilizan todas las tecnologías.
- **Validar, no devolver ceros.** Una entrada inválida lanza `ValueError` con un mensaje claro en español.
- **Reproducibilidad.** Cada módulo tiene pruebas con los valores de su Excel de origen.

## 5. Versionamiento

- **Rama principal:** `main`, que siempre funciona y pasa las pruebas.
- **Ramas de trabajo:** una por tema (`reestructuracion`, `mar/mareomotriz`, `solar/fotovoltaica`, etc.), fusionadas a `main` al terminar.
- **Commits:** en español, con prefijo de tipo: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`.
- **Etiquetas:** versionado semántico (`vMAYOR.MENOR.PARCHE`) en cada versión publicada, con su entrada en `CHANGELOG.md`.

## 6. Hoja de ruta

| Versión | Contenido |
|---|---|
| 1.0.0 | Caudal de equipamiento por consola |
| 2.0.0 | Interfaz Streamlit y energía diaria |
| 3.0.0 | Canal de derivación y tubería forzada |
| 4.0.0 | Reestructuración multitecnología, módulos comunes y pruebas automáticas |
| 4.1.0 | Mareomotriz: energía potencial y LCOE |
| 4.x | LCOE para la hidráulica, pendientes del módulo hidráulico y nuevas tecnologías según avance el estudio |
