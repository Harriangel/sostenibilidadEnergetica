# Digitalización del gráfico de Agüera Soriano (2001)

Para repetirla desde la carpeta `especificacionTurbinas` (necesita numpy, Pillow y matplotlib):

```
mkdir salida
python digitalizacion/digitalizar.py figuras/kaplanGraficoDisenoNs.png salida
python digitalizacion/procesar.py salida
```

- `digitalizar.py` calibra los ejes con la cuadrícula, sigue cada curva y guarda los puntos (`puntos/`), los ajustes en píxeles (`ajustesPixeles.json`) y la superposición de validación (`superposicion.png`).
- `procesar.py` convierte los puntos a las unidades de cada eje, ajusta las fórmulas (`../datos/ajustesUnidadesReales.json`), genera la tabla (`../datos/aguera2001CurvasDisenoNs.csv`) y dibuja el gráfico limpio (`../figuras/aguera2001CurvasDisenoNs.png` y `.svg`).
