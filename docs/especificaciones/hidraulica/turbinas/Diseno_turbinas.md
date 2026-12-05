# Diseño de turbinas hidráulicas: fórmulas e información faltante

Análisis del libro `Diseño_de_una_turbina.xlsx` para incorporarlo al módulo hidráulico. Recoge, hoja por hoja, las entradas, las fórmulas celda por celda, los resultados, los errores encontrados y la información que falta. Los nombres de variable propuestos están en camelCase, según las convenciones del proyecto.

El libro tiene cinco hojas:

| Hoja | Contenido | Estado |
|---|---|---|
| `Pelton` | Triángulos de velocidad y rendimiento hidráulico de una Pelton (H = 200 m, Q = 0,6 m³/s) | Completa; un dato de entrada no se usa |
| `Pelton_V2` | Pérdidas en la tubería (Colebrook y Darcy-Weisbach), altura neta, potencia, triángulos y dimensionamiento del rodete y las cucharas | Completa; con inconsistencias |
| `Francis` | Triángulos de velocidad, altura, caudal y ángulos de una Francis a partir de su geometría | Incompleta; ángulos en radianes rotulados como grados |
| `Kaplan` | Velocidad específica, caudal y diámetros de una Kaplan (ejercicio de la central de Aschach) | Incompleta; coeficientes leídos a mano de un gráfico |
| `TuboDescarga` | Solo un esquema del tubo de aspiración | Sin cálculos; la metodología se añadió en la sección 6 |

Revisé las fórmulas de cada celda, los cuadros de texto con ecuaciones, los comentarios y las imágenes, y recalculé los resultados de forma independiente.

Esta versión incorpora material complementario:
- la tabla de selección de turbinas por velocidad específica;
- la tabla de número de álabes y relación de diámetros de la Kaplan en función del salto;
- la metodología del tubo de descarga (ecuaciones 24 a 26);
- la referencia del gráfico de diseño de la Kaplan;
- figuras de apoyo.

Las figuras están en la carpeta `figuras/`, junto a este documento.

**Decisiones tomadas** (incorporadas en esta versión):
1. **Selección de turbina:** se hace por ns; se advierte cuando el salto queda fuera del rango del tipo (sección 5.1).
2. **Fuente principal de la Kaplan:** el gráfico de Agüera Soriano (2001), ya digitalizado (sección 10). La tabla por salto de la sección 5.2 queda solo como referencia.
3. **Nombre de la turbina de flujo cruzado:** "Ossberger (Michell-Banki)".
4. **Tubo de descarga:** se documenta la metodología, pero no se incluyen ejercicios ni pruebas mientras no haya un ejemplo concreto (sección 6).

**Estado de la implementación (v4.3.0):** implementadas la altura neta (`DisenoTuberiaForzada.calcularAlturaNeta`), la selección por ns (`seleccionTurbina.py`), las curvas de Agüera Soriano (`curvasAguera.py`) y las turbinas Pelton, Francis (problema inverso) y Kaplan (`turbinaPelton.py`, `turbinaFrancis.py`, `turbinaKaplan.py`), con las pruebas de la sección 9.1. Quedan pendientes el tubo de descarga, el diseño directo de la Francis y el esquema único de eficiencias.

---

## 1. Hoja `Pelton`

### 1.1 Entradas

| Celda | Variable | Símbolo | Valor | Unidad | Nota |
|---|---|---|---|---|---|
| H35 | `alturaNeta` | H | 200 | m | La leyenda la define como "altura de salto neta" |
| H36 | `caudal` | Q* | 0,6 | m³/s | **No interviene en ningún cálculo** |
| H37 | `velocidadGiro` | n | 600 | rpm | |
| H38 | `velocidadAngular` | ω | 62,8319 | rad/s | Fórmula `=n·2π/60`; rotulada "n" y con unidad "m/s" (debe ser ω, en rad/s) |
| H39 | `diametroRodete` | D (Dm) | 0,83 | m | En la leyenda es Dm |
| H40 | `coeficienteInyector` | kv | 0,97 | — | |
| L37 | `anguloSalidaAbsoluto` | α2 | 90 | ° | Supuesto de diseño; no aparece en ninguna fórmula, está implícito en la de β2 |
| H32 | `densidadAgua` | ρ | 1000 | kg/m³ | No se usa |
| H33 | `gravedad` | g | 9,81 | m/s² | |

### 1.2 Cálculos

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| L32 | `velocidadTeorica` (ve) | √(2gH) | 62,6418 | m/s |
| L33 | `velocidadChorro` (v1) | kv · ve | 60,7626 | m/s |
| L35 | `perdidaInyector` (Hiny) | (ve² − v1²) / 2g | 11,8200 | m |
| L40 | `velocidadArrastre` (u) | ω · D / 2 | 26,0752 | m/s |
| L41 | `velocidadRelativaEntrada` (w1) | v1 − u | 34,6874 | m/s |
| L42 | `velocidadRelativaSalida` (w2) | w1 (sin fricción en la cuchara) | 34,6874 | m/s |
| L44 | `anguloSalidaRelativo` (β2) | arccos(u / w2), consecuencia de α2 = 90° | 41,2603 | ° |
| L45 | `velocidadSalida` (v2) | w2 · sen β2 | 22,8757 | m/s |
| L46 | `perdidaSalida` (Hs) | v2² / 2g | 26,6716 | m (rotulada "m/s") |
| L48 | `alturaEuler` (Ht) | u (v1 − u)(1 + cos β2) / g | 161,5084 | m |
| L49 | `alturaEuler` (comprobación) | H − (Hiny + Hs) | 161,5084 | m |
| L51 | `rendimientoHidraulico` (ηh) | Ht / H | 0,80754 | — |

### 1.3 Observaciones

- **La comprobación de L49 no es independiente.** Con α2 = 90°, w2 = w1 y cos β2 = u/w2, las dos expresiones de Ht se reducen algebraicamente a lo mismo:

  ```
  Ht = u · v1 / g        ηh = 2 · kv² · (u / v1)
  ```

  Siempre coinciden, así que no detectan errores. En el aplicativo conviene usar la forma simplificada y dejar la de Euler como verificación interna.
- **Validez:** la fórmula de β2 solo existe si u ≤ w1, es decir, u/v1 ≤ 0,5. Por encima, arccos recibe un valor mayor que 1 y Excel da error. El aplicativo debe validarlo.
- **Velocidad de arrastre baja:** aquí u/v1 = 0,429. El óptimo usual de una Pelton está cerca de 0,45–0,47 (la hoja `Pelton_V2` usa 0,46). Con 0,46, el diámetro sería unos 0,89 m en lugar de 0,83 m.
- **Q sin usar:** no se calcula la potencia, el diámetro del chorro (sería 0,112 m) ni la velocidad específica.

---

## 2. Hoja `Pelton_V2`

Integra la tubería forzada con la turbina: calcula las pérdidas, la altura neta y la potencia, y dimensiona el rodete. Es el mismo encadenamiento que quedó pendiente en el módulo 3 del aplicativo (calcular hf y Hn).

### 2.1 Entradas

| Celda | Variable | Símbolo | Valor | Unidad | Nota |
|---|---|---|---|---|---|
| K9 | `saltoBruto` | Hb | 400 | m | |
| K10 | `caudal` | Q | 4,7517 | m³/s | Valor escrito a mano; es v·πD²/4 = 4,75166 redondeado |
| K11 | `velocidadTuberia` | v | 5 | m/s | |
| K13 | `diametroTuberia` | D | 1,1 | m | |
| K14 | `longitudTuberia` | L | 630 | m | |
| K16 | `materialTuberia` | — | "Acero laminado oxidado" | — | Rotulada "n" por error |
| K17 | `rugosidadAbsoluta` | ε | 0,0002 | m | El comentario asigna 0,2 mm al hierro galvanizado, no al material de K16 |
| K19 | `densidadAgua` | ρ | 1000 | kg/m³ | |
| K20 | `viscosidad` | μ | 0,001 | Pa·s | |
| K21 | `gravedad` | g | 9,8 | m/s² | La hoja `Pelton` usa 9,81 |
| K23 | `eficienciaGlobal` | η | 0,92 | — | |
| K25 | `velocidadGiro` | n | 500 | rpm | |
| K26 | `coeficienteInyector` | kv | 0,98 | — | |
| K27 | `anguloSalidaAbsoluto` | α2 | 90 | ° | Supuesto |
| K28 | `relacionVelocidades` | u/v1 | 0,46 | — | |

### 2.2 Cálculos

**Pérdidas en la tubería:**

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| C37 | `rugosidadRelativa` (εr) | ε / D | 0,000181818 | — |
| C39 | `reynolds` (Re) | ρ·v·D / μ | 5.500.000 | — |
| C40 | `factorFriccion` (f) | Colebrook: 1/√f = −2·log10(εr/3,7 + 2,51/(Re·√f)), resuelto con Solver | 0,0136770 | — |
| B43 | residuo de Colebrook | −2·log10(…) − 1/√f | 1,7 × 10⁻⁹ | — |
| G38 | `perdidaFriccion` (hf), por velocidad | f · (L/D) · v²/2g | 9,99132 | m |
| G42 | `perdidaFriccion` (hf), por caudal | f · 8·L·Q² / (g·π²·D⁵) | 9,99149 | m |
| G44 | `alturaNeta` (Hn) | Hb − hf | 390,0087 | m |
| K38 | `potencia` (Pe) | η·ρ·g·Q·Hn | 16.708.489 | W |
| K40 | `potencia` (Pe) | Pe / 735,5 | 22.717,2 | CV |

**Triángulos de velocidad:**

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| G49 | ve | √(2g·Hn) | 87,4309 | m/s |
| G50 | v1 | kv · ve | 85,6823 | m/s |
| G52 | Hiny | (ve² − v1²) / 2g | 15,4443 | m |
| G56 | u1 | (u/v1) · v1 | 39,4139 | m/s |
| G57 | u2 | u1 (α1 = 0°, α2 = 90°) | 39,4139 | m/s |
| G59 | w1 | v1 − u1 | 46,2685 | m/s |
| G60 | w2 | w1 | 46,2685 | m/s |
| K51 | β2 | arccos(u2 / w2) | 31,5863 | ° |
| K49 | v2 | √(w2² − u2²) | 24,2346 | m/s |
| K54 | Hs | v2² / 2g | 29,9651 | m |
| K57 | Ht (Euler) | u1·(v1 − u1)·(1 + cos β2) / g | 344,5992 | m |
| K58 | Ht (comprobación) | Hn − (Hiny + Hs) | 344,5992 | m |
| K61 | ηh | Ht / Hn | 0,883568 | — |

**Dimensionamiento:**

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| G68 | `diametroChorro` (d) | √(4Q / (π·v1)) | 0,26573 | m |
| K68 | `diametroRodete` (Dm) | 2·u1 / ω, con ω = 2πn/60 | 1,50550 | m |
| G71 | `anchoCuchara` (B) | 2,5 · d | 0,66431 | m |
| G74 | `longitudCuchara` (L) | 2,1 · d | 0,55802 | m |
| G77 | `profundidadCuchara` (T) | 0,85 · d | 0,22587 | m |
| K71 | `numeroCucharas` (z) | REDONDEAR(π·Dm / (2d); 0) | 9 | — |

Comprobé el factor de fricción con mi propia solución de Colebrook (0,01367700633, igual a la de Solver) y los demás resultados.

### 2.3 Errores e inconsistencias

1. **Cuadro de texto de hf por caudal:** muestra `f·8LQ²/(gπD²)`, pero la celda usa (correctamente) `g·π²·D⁵`. Escrita como en el cuadro, la fórmula daría 41,8 m en lugar de 10,0 m.
2. **Eficiencias contradictorias:**
   - la potencia usa una eficiencia global η = 0,92;
   - la misma hoja calcula un rendimiento hidráulico ηh = 0,884;
   - la eficiencia global (ηh·ηv·ηm·ηgenerador) no puede superar a la hidráulica.

   Hay que definir un esquema de eficiencias único (sección 7).
3. **Un solo chorro:**
   - el diámetro del chorro y la velocidad específica se calculan como si toda el agua pasara por un inyector;
   - con estos datos la velocidad específica es ns ≈ 43,5, alto para una Pelton de un chorro, donde lo usual es hasta unos 30;
   - Dm/d = 5,7 es bajo, cuando lo usual es superior a unos 7–8.

   Con varios chorros mejora:

   | Chorros | ns por chorro | d (m) | Dm/d |
   |---|---|---|---|
   | 1 | 43,5 | 0,266 | 5,7 |
   | 2 | 30,7 | 0,188 | 8,0 |
   | 4 | 21,7 | 0,133 | 11,3 |
   | 6 | 17,8 | 0,108 | 13,9 |

   Falta el número de inyectores como entrada.
4. **Número de cucharas:** la fórmula z = π·Dm/(2d) da 9 y no tiene fuente. Una expresión empírica usual, z = Dm/(2d) + 15, da unas 18. Falta la referencia de la fórmula elegida.
5. **Dato escrito a mano:** el caudal y el factor de fricción son valores fijos (el segundo, resultado de Solver), así que no se recalculan si cambian D, v o ε. En el aplicativo, Q se calcula a partir de v y D, o al revés, y f se resuelve con la iteración que ya existe en `DisenoTuberiaForzada`.
6. **Rugosidad:** el material de K16 (acero laminado oxidado) no coincide con el valor (0,2 mm, el del hierro galvanizado según el comentario). Además, el comentario da 0,0015 mm para el acero asfaltado; conviene revisarlo contra la tabla de rugosidades del aplicativo.
7. **Constantes:** usa CV = 735,5 W; la hoja `Kaplan` usa 735,49875 W.

---

## 3. Hoja `Francis`

Ejercicio inverso: a partir de la geometría del rodete, la velocidad de giro y la potencia, calcula la altura, el caudal y los ángulos. Las imágenes fijan β1 = 90° (entrada radial relativa) y α2 = 90° (salida sin giro).

### 3.1 Entradas

| Celda | Variable | Símbolo | Valor | Unidad | Nota |
|---|---|---|---|---|---|
| H9 | `diametroEntrada` | D1 | 0,38 | m | |
| H10 | `diametroSalida` | D2 | 0,26 | m | |
| H11 | `anchoEntrada` | b1 | 0,06 | m | |
| H12 | `anchoSalida` | b2 | 0,18 | m | |
| H14 | `potencia` | Pe | 186 | kW | |
| H15 | `rendimientoHidraulico` | ηh | 0,9 | — | |
| H17 | `velocidadGiro` | n | 950 | rpm | |
| H18 | `velocidadAngular` | ω | 99,4838 | rad/s | Rotulada "n" |
| L12 | `rendimientoMecanico` | ηm | 0,98 | — | Su comentario dice "Suposición" |
| H6, H7 | ρ, g | | 1000; 9,81 | | |
| (imagen) | β1 y α2 | | 90 y 90 | ° | Supuestos fijos, no son celdas |

### 3.2 Cálculos

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| L6 | u1 | ω · D1 / 2 | 18,9019 | m/s |
| L7 | u2 | u1 · D2 / D1 | 12,9329 | m/s |
| L8 | Ht | u1² / g (con β1 = 90°, vu1 = u1; con α2 = 90°, vu2 = 0) | 36,4202 | m |
| L10 | H | Ht / ηh | 40,4669 | m |
| L14 | Q | Pe / (ηh · ηm · ρ · g · H) | 0,531221 | m³/s |
| L16 | vm1 | Q / (π · D1 · b1) | 7,41635 | m/s |
| L17 | vm2 | Q / (π · D2 · b2) | 3,61310 | m/s |
| L19 | α1 | ATAN(vm1 / u1) | 0,37390 | **rad**, rotulada "°" |
| L20 | β2 | ATAN(vm2 / u2) | 0,27243 | **rad**, rotulada "°" |

### 3.3 Errores e información faltante

1. **Ángulos en radianes:** α1 y β2 están en radianes, aunque la unidad dice "°". En grados son **α1 = 21,4231°** y **β2 = 15,6089°**; falta `GRADOS()`.
2. **Triángulos incompletos.** Faltan:
   - v1 = √(u1² + vm1²) = 20,30 m/s;
   - w1 = vm1 = 7,42 m/s;
   - w2 = √(u2² + vm2²) = 13,43 m/s;
   - v2 = vm2 = 3,61 m/s;
   - la pérdida a la salida, v2²/2g = 0,67 m.
3. **Rendimiento volumétrico:** no aparece; equivale a suponer ηv = 1. Tampoco se considera el espesor de los álabes en las áreas de paso.
4. **Velocidad específica:** no se calcula. Con estos datos ns ≈ 148, un valor normal para una Francis. Sirve para validar el tipo de turbina.
5. **Dirección de cálculo:** la hoja resuelve "geometría → H y Q". Para el aplicativo hace falta la dirección contraria, "H y Q → geometría", que es la que interesa al diseñar con el Qe y la Hn del aplicativo. Para eso se necesitan relaciones de diseño en función de ns (D1, D2, b1, ángulos), que el libro no trae para la Francis.

---

## 4. Hoja `Kaplan`

Ejercicio de la central de Aschach (Austria). Los coeficientes z y Ca² se leyeron a mano de un gráfico de relaciones de diseño contra la velocidad específica, incluido como imagen.

### 4.1 Entradas

| Celda | Variable | Símbolo | Valor | Unidad | Nota |
|---|---|---|---|---|---|
| H9 | `alturaNeta` | H | 17,5 | m | |
| H11 | `relacionDiametros` | Di/De | 0,4 | — | |
| H13 | `potencia` | Pe | 100.000 | CV | |
| H14 | `potencia` | Pe | 73.549,875 | kW | Pe · 735,49875 / 1000 |
| H15 | `rendimientoHidraulico` | ηh | 0,9 | — | **No se usa** |
| H17 | `velocidadGiro` | n | 68,2 | rpm | |
| H18 | `velocidadAngular` | ω | 7,1419 | rad/s | Rotulada "n" |
| L9 | `numeroAlabes` | z | 6 | — | Leído del gráfico con ns ≈ 600 |
| L10 | `coeficienteDescarga2` | Ca² | 0,26 | — | Leído del gráfico; interpolando la recta del gráfico da unos 0,27 |
| L12 | `rendimiento` | η | 0,94 | — | Usado como rendimiento global |
| H6, H7 | ρ, g | | 1000; 9,81 | | |

### 4.2 Cálculos

| Celda | Variable | Fórmula | Valor | Unidad |
|---|---|---|---|---|
| L6 | `velocidadEspecifica` (ns) | n · √Pe(CV) / H^1,25 | 602,541 | — (rotulada rpm) |
| L7 | ns "en rad/s" | ns · 2π/60 | 63,098 | Sin significado físico |
| L11 | Ca | √Ca² | 0,50990 | — |
| L14 | `velocidadAxial` (va) | Ca · √(2gH) | 9,44833 | m/s |
| L16 | Q | Pe / (η·ρ·g·H) | 455,771 | m³/s |
| L19 | `diametroExterior` (De) | √(4Q / (π·va·(1 − (Di/De)²))) | 8,55089 | m |
| L18 | `diametroInterior` (Di) | √(4Q·(Di/De)² / (π·va·(1 − (Di/De)²))) = (Di/De)·De | 3,42036 | m |

### 4.3 Errores e información faltante

1. **ηh = 0,9 sin uso:** el caudal se calcula con η = 0,94. Falta aclarar si 0,94 es la eficiencia global y qué papel tiene 0,9 (sección 7).
2. **ns "en rad/s" (L7):** multiplicar la velocidad específica por 2π/60 no da una magnitud estándar. Si se quiere una velocidad específica adimensional, es Ωs = ω·√(P/ρ)/(gH)^(5/4), que aquí vale unos 3,12. Propongo eliminar L7 o reemplazarla por Ωs.
3. **Gráfico leído a mano:** z y Ca² dependen de ns, pero se escribieron a mano. El gráfico proviene de Agüera Soriano (2001) y ya está digitalizado; en la Kaplan sus curvas son rectas con fórmula sencilla (sección 10).
4. **Triángulos de velocidad:** faltan los de la Kaplan (u en la punta y en el cubo, ángulos de los álabes), así como el número de álabes del distribuidor y la altura de aspiración.
5. **Velocidad sincrónica:** n = 68,2 rpm es sincrónica a 50 Hz (60·50/68,2 ≈ 44 pares de polos). El libro no lo verifica, y en Colombia y México la red es de **60 Hz**. Falta la regla n = 60·f/p con f y p como entradas, para elegir una velocidad de giro que sea sincrónica.
6. **Dos fuentes distintas para z y Di/De.** El gráfico de Agüera Soriano los da en función de ns, y la tabla de la sección 5.2 en función del salto. Para Aschach no coinciden:

   | Fuente | z | Di/De |
   |---|---|---|
   | Gráfico, con ns = 602,5 (lo que usa el Excel) | 6 | 0,4 |
   | Tabla de la sección 5.2, con H = 17,5 m | ≈ 4 (3,8 interpolando) | ≈ 0,38 |

   **Decisión:** rige el gráfico de Agüera Soriano. Con sus fórmulas digitalizadas (sección 10.3), Aschach da z = 5,8 → 6, Ca² = 0,273 (el Excel leyó 0,26) y η* = 0,942 (el Excel usó 0,94). Con esos valores, De = 8,437 m en lugar de 8,551 m.

---

## 5. Tablas de apoyo para seleccionar y dimensionar

### 5.1 Selección del tipo de turbina por velocidad específica

Figura: `figuras/tablaSeleccionTurbinaNs.png`. Velocidad específica con la definición de los ejercicios: ns = n·√Pe(CV) / H^1,25, con n en rpm y H en m.

| Tipo de turbina | ns mínimo | ns máximo | H mínimo (m) | H máximo (m) |
|---|---|---|---|---|
| Ossberger (Michell-Banki) | 10 | 200 | 1 | 200 |
| Pelton con 1 inyector | 10 | 35 | 100 | 400 |
| Pelton con 2 inyectores | 26 | 50 | 100 | 800 |
| Pelton con 4 inyectores | 51 | 72 | 100 | 400 |
| Francis muy lenta | 58 | 70 | 200 | 400 |
| Francis lenta | 70 | 120 | 100 | 200 |
| Francis media | 120 | 200 | 50 | 100 |
| Francis rápida | 200 | 300 | 25 | 50 |
| Francis muy rápida | 300 | 450 | 15 | 25 |
| Kaplan lenta | 270 | 500 | 15 | 50 |
| Kaplan rápida | 500 | 800 | 5 | 15 |
| Kaplan muy rápida | 800 | 1100 | — | 5 |

Observaciones para el aplicativo:
- **Los rangos se solapan.** Por ejemplo, Ossberger (Michell-Banki) cubre de 10 a 200; Pelton de 1 y de 2 inyectores comparten 26–35; Pelton de 4 inyectores y Francis muy lenta comparten 58–70; Francis muy rápida y Kaplan lenta comparten 300–450. Por eso la selección debe devolver **todas las turbinas candidatas**, no una sola.
- **Los dos criterios no siempre coinciden.** Con los casos del Excel:

  | Caso | ns | H (m) | Candidatas por ns | Candidatas por H | Ambos criterios |
  |---|---|---|---|---|---|
  | `Pelton` (con ηh, sin ηm) | 28,7 | 200 | Ossberger, Pelton 1 y 2 inyectores | 6 tipos | Ossberger, Pelton 1 y 2 inyectores |
  | `Pelton_V2` | 43,5 | 390 | Ossberger, Pelton 2 inyectores | Pelton 1, 2 y 4 inyectores, Francis muy lenta | **Pelton 2 inyectores** |
  | `Francis` | 148,0 | 40,5 | Ossberger, Francis media | Ossberger, Francis rápida, Kaplan lenta | Ossberger |
  | `Kaplan` (Aschach) | 602,5 | 17,5 | Kaplan rápida | Ossberger, Francis muy rápida, Kaplan lenta | Ninguna |

  **Decisión:** seleccionar por ns, el criterio principal; si el salto queda fuera del rango del tipo, mostrar una advertencia (no se descarta la turbina). Con los casos anteriores:
  - `Pelton_V2`: Pelton 2 inyectores, sin advertencia; también Ossberger, con advertencia (H = 390 m supera 200 m).
  - `Kaplan` (Aschach): Kaplan rápida, con advertencia de que H = 17,5 m supera el rango de 5 a 15 m.
  - `Francis`: Ossberger o Francis media; esta última con advertencia de que H = 40,5 m está por debajo de 50 m.
- **Pelton_V2:** la tabla confirma lo señalado en la sección 2.3: con ns = 43,5 corresponde una Pelton de 2 inyectores, no de uno.
- **Potencia por rodete:** ns se calcula con la potencia de un solo rodete. Si la central tiene varias unidades, hay que dividir la potencia entre ellas.
- **Fuente:** falta la referencia bibliográfica de esta tabla.

### 5.2 Kaplan: número de álabes y relación de diámetros según el salto

Figura: `figuras/kaplanAlabesRelacionDiametros.png`.

| H (m) | 5 | 20 | 40 | 50 | 60 | 70 |
|---|---|---|---|---|---|---|
| z (álabes) | 3 | 4 | 5 | 6 | 8 | 8–10 |
| Di/De | 0,3 | 0,4 | 0,5 | 0,55 | 0,6 | 0,7 |

**Uso en el aplicativo:** solo como referencia. El diseño de la Kaplan se hace con el gráfico de Agüera Soriano (sección 10); esta tabla puede mostrarse junto al resultado para comparar. Falta su referencia bibliográfica.

---

## 6. Tubo de descarga (aspiración)

> **Alcance:** por ahora solo se documenta la metodología. No se incluyen ejercicios ni pruebas de aceptación hasta contar con un ejemplo concreto.

Figura: `figuras/tuboDescargaEsquema.png`. El tubo es cónico, con un giro de 90° y una cierta longitud. La sección 2 es la salida del rodete (entrada del tubo) y la sección s es la descarga al nivel de aguas abajo.

**Balance de energía entre la entrada y la salida del tubo (ecuación 24):**

```
P2/(ρg) + v2²/(2g) + h2 = Ps/(ρg) + vs²/(2g) + hs + hL,des
```

hL,des es la pérdida de carga por rozamiento en el tubo de descarga.

**Con presión atmosférica a la salida, Ps = Pa (ecuación 25):**

```
(Pa − P2)/(ρg) = (v2² − vs²)/(2g) + (h2 − hs) − hL,des
```

Da la depresión a la salida del rodete para una cota de instalación dada.

**Límite de cavitación, P2 = Pv (ecuación 26):**

```
v2²/(2g) = vs²/(2g) + (Pa − Pv)/(ρg) − (h2 − hs) + hL,des
```

Es la máxima energía cinética aprovechable a la salida del rodete sin que se produzca cavitación.

Verifiqué que la 25 y la 26 se obtienen de la 24 sin errores de signo. Para el aplicativo conviene despejar la 26 en la forma que se usa al diseñar, la **altura de aspiración máxima** (cota de la salida del rodete sobre el nivel de aguas abajo):

```
(h2 − hs)max = (Pa − Pv)/(ρg) − (v2² − vs²)/(2g) + hL,des
```

Con la cota real de instalación, la ecuación 25 da P2, y el aplicativo debe advertir si P2 < Pv.

### 6.1 Entradas y lo que falta

| Variable | Cómo se obtiene | Estado |
|---|---|---|
| Q | Qe del módulo 1 (por unidad) | Disponible |
| v2 | Q / A2. A2 es el área de salida del rodete: π·D2²/4 en la Francis y π·(De² − Di²)/4 en la Kaplan | Disponible al dimensionar la turbina |
| vs | Q / As | **Falta** el diámetro o área de salida del tubo, o el criterio para elegirlo (ángulo del cono y longitud) |
| Pa | Presión atmosférica del sitio | **Falta** la altitud y la fórmula o tabla para convertirla, o una entrada directa |
| Pv | Presión de vapor del agua | **Falta** la temperatura y una tabla o correlación de Pv, o una entrada directa |
| hL,des | Pérdida en el tubo | **Falta** el modelo: valor directo, coeficiente de pérdida o rendimiento del tubo |
| Margen de seguridad | Separación respecto al límite de cavitación | No está en la metodología: la ecuación 26 da el límite exacto. Decidir si se agrega un margen, por ejemplo el coeficiente de Thoma (σ) |

En la Pelton no aplica, porque descarga a presión atmosférica sin tubo de aspiración.

---

## 7. Información faltante transversal

| # | Tema | Qué falta | Por qué importa |
|---|---|---|---|
| 1 | **Esquema de eficiencias** | Definir ηh, ηv, ηm y ηgenerador, y su producto como η global. Hoy cada hoja usa una distinta y en `Pelton_V2` la global (0,92) supera a la hidráulica (0,884). | El módulo 1 ya usa una eficiencia total; debe ser coherente con la de la turbina |
| 2 | **Selección del tipo de turbina** | Resuelto: tabla de la sección 5.1, selección por ns con advertencia por salto. Falta la fuente de la tabla | Elegir la turbina a partir de Qe y Hn, y que el factor K del módulo 1 corresponda a la turbina elegida (Ossberger (Michell-Banki), K = 0,15). En el módulo 1, renombrar "Ossberger" a "Ossberger (Michell-Banki)" |
| 3 | **Velocidad sincrónica** | Frecuencia de la red (60 Hz en Colombia y México) y pares de polos | Fija la velocidad de giro, de la que dependen los diámetros |
| 4 | **Número de chorros (Pelton)** | Entrada y criterio de selección | Cambia el diámetro del chorro, la relación Dm/d y la velocidad específica |
| 5 | **Gráfico de diseño** | Resuelto: digitalizado, con fórmulas y tablas (sección 10); rige sobre la tabla por salto | Permite calcular Kaplan y Francis automáticamente |
| 6 | **Diseño directo de la Francis** | Relaciones D1, D2, b1, b2 y ángulos en función de ns | La hoja solo resuelve el problema inverso |
| 7 | **Fuentes de los coeficientes empíricos** | Referencias para las proporciones de la cuchara (2,5d; 2,1d; 0,85d), la fórmula de z, los rangos de u/v1 y las dos tablas de la sección 5 | Trazabilidad del cálculo |
| 8 | **Tubo de aspiración y cavitación** | Metodología documentada (sección 6); sin ejercicios por ahora. Para implementarlo faltan Pa (o la altitud), Pv (o la temperatura), el modelo de hL,des, el área de salida del tubo y la decisión sobre un margen de seguridad | Define la cota de instalación de la turbina |
| 9 | **Constantes** | Unificar g (9,81 o 9,8) y el CV (735,5 o 735,49875 W) | Evitar diferencias entre módulos; en el aplicativo g ya es un parámetro editable (9,8 por defecto) |
| 10 | **Enunciados** | Solo la hoja `Kaplan` identifica su ejercicio; faltan los enunciados de los demás | Documentar los casos de prueba |

---

## 8. Figuras para el aplicativo

Las figuras van en `docs/especificaciones/hidraulica/figuras/` para que la interfaz las muestre con `st.image` junto a cada cálculo.

| Archivo | Contenido | Dónde usarla |
|---|---|---|
| `tablaSeleccionTurbinaNs.png` | Tabla de tipos de turbina por ns y H | Selección de turbina; también como tabla de datos (sección 5.1) |
| `rodeteRadialTriangulos.png` | Vista del rodete con los triángulos de velocidad a la entrada (u1, v1, w1) y a la salida (u2, v2, w2) | Explicación de los triángulos de velocidad (Francis) |
| `francisTrianguloEntrada.png`, `francisTrianguloSalida.png` | Triángulos de la Francis con β1 = 90° y α2 = 90° | Francis |
| `francisRodeteEjercicio.png` | Corte del rodete con D1, D2, b1 y b2 (datos del ejercicio) | Francis: significado de las dimensiones |
| `peltonDiametroRodete.png` | Rodete Pelton con el chorro y el diámetro Dm | Pelton: diámetro del rodete |
| `peltonTriangulosVelocidad.png` | Triángulos de entrada y salida de la Pelton | Pelton |
| `peltonProporcionesCuchara.jpeg` | Cuchara con B = 2,5d, L = 2,1d y T = 0,85d | Pelton: dimensiones de la cuchara |
| `peltonEsquemaEjercicio.png` | Esquema de la instalación (datos del ejercicio) | Referencia del caso de prueba |
| `aguera2001CurvasDisenoNs.png` / `.svg` | Gráfico de Agüera Soriano (2001) redibujado desde la digitalización, sin marcas del ejercicio, en paneles | Kaplan y Francis; en la interfaz conviene marcar el ns calculado |
| `kaplanGraficoDisenoNs.png` | Gráfico original de Agüera Soriano (2001), con la lectura del ejercicio marcada en verde | Solo como referencia |
| `kaplanAlabesRelacionDiametros.png` | Tabla de z y Di/De según H | Kaplan; también como tabla de datos (sección 5.2) |
| `kaplanEsquemaAschach.png` | Corte de la Kaplan con Di y De (datos de Aschach) | Kaplan: significado de Di y De |
| `tuboDescargaEsquema.png` | Tubo de descarga con las secciones 2 y s | Tubo de descarga |

Notas:
- **Gráfico de Agüera Soriano:** la imagen original tiene marcada la lectura del ejercicio (línea verde en ns = 600). Para la interfaz se usa la versión redibujada, que el aplicativo puede generar desde las fórmulas para marcar el ns de cada cálculo.
- **Figuras con datos del ejercicio:** las de Pelton, Francis y Kaplan muestran valores concretos (H = 200 m, D1 = 38 cm, Pe = 100.000 CV, etc.). En la interfaz deben presentarse como ejemplo, o reemplazarse por versiones sin valores.
- **Tablas de la sección 5:** también deben estar en el código como datos, no solo como imagen, para que el aplicativo las use.

---

## 9. Integración con el aplicativo

La cadena natural es:

```
Módulo 1 → Qe (caudal de diseño)
Módulo 3 → D de la tubería, hf = f·(L/D)·v²/2g, Hn = Hb − hf     (lo que hace Pelton_V2)
Nuevo módulo de turbinas → ns → tipo de turbina → triángulos, rendimiento y dimensiones
```

Para la implementación:
- **Módulo 3:** primero agregar la longitud y el salto bruto para calcular hf y Hn (el pendiente nº 2 de `contextoAplicativo.md`). `Pelton_V2` sirve como caso de prueba: con D = 1,1 m, v = 5 m/s, L = 630 m, ε = 0,2 mm y Hb = 400 m, hf = 9,99132 m y Hn = 390,0087 m.
- **Clases por tipo:** una clase por turbina (`TurbinaPelton`, `TurbinaFrancis`, `TurbinaKaplan`) y otra para el tubo de aspiración, todas en `energias/hidraulica/`.
- **Validaciones** en lugar de errores silenciosos:
  - u/v1 ≤ 0,5 en la Pelton;
  - ángulos siempre en grados en las salidas;
  - ns dentro del rango del tipo elegido.

### 9.1 Valores para las pruebas de aceptación (tal como los calcula el Excel)

| Hoja | Valores |
|---|---|
| `Pelton` (H = 200 m, n = 600 rpm, D = 0,83 m, kv = 0,97, g = 9,81) | ve = 62,6418390534633; v1 = 60,7625838818594; Hiny = 11,82; u = 26,07521902479528; β2 = 41,26032700200929°; v2 = 22,87566902925554; Hs = 26,671571535985784; Ht = 161,5084284640142; ηh = 0,807542142320071 |
| `Pelton_V2` | Re = 5.500.000; f = 0,013677006332060492; hf (v) = 9,991319560758475; Hn = 390,0086804392415; Pe = 16.708.489,489537785 W; v1 = 85,68232606085931; u1 = 39,413869987995284; β2 = 31,586338096527918°; Ht = 344,59918975833966; ηh = 0,8835679999999998; d = 0,2657259339111328; Dm = 1,5054989363929803; z = 9 |
| `Francis` | u1 = 18,90191579909859; u2 = 12,932889757277982; Ht = 36,42022638901252; H = 40,46691821001391; Q = 0,5312209817149255; vm1 = 7,416354834566645; vm2 = 3,613095945045288; α1 = 0,37390283022665255 rad (21,4231°); β2 = 0,2724268856580846 rad (15,6089°) |
| `Kaplan` | ns = 602,5412912265951; va = 9,448333186335038; Q = 455,7713579282972; Di = 3,420356089585046; De = 8,550890223962613 |

Algunos valores dependen de datos fijos del Excel: f se resolvió con Solver, Q de `Pelton_V2` está redondeado, y z y Ca² de la Kaplan se leyeron del gráfico. Las pruebas deben usar esos mismos valores como entrada o comparar con la tolerancia que corresponda.

Para la Kaplan conviene tener dos pruebas:
- **Reproducir el Excel:** pasar Ca² = 0,26 y η = 0,94 como entradas.
- **Usar las fórmulas digitalizadas** (sección 10.3): ns = 602,541; z = 5,785 → 6; Ca² = 0,27291; η* = 0,9423; Q = 454,64 m³/s; va = 9,680 m/s; De = 8,437 m; Di = 3,375 m. Tolerancia del orden de 1e-3, por la precisión de la digitalización.

---

## 10. Digitalización del gráfico de Agüera Soriano (2001)

### 10.1 ¿El libro trae la fórmula del gráfico?

La referencia es un libro de texto, no un artículo. No tengo acceso a su contenido, así que no puedo confirmar si presenta ecuaciones para estas curvas. Gráficos de este tipo suelen construirse a partir de datos de turbinas existentes y presentarse solo de forma gráfica. Si el capítulo trae una tabla o ecuaciones, deben reemplazar la digitalización.

Mientras tanto, el gráfico se digitalizó y se ajustaron fórmulas a cada curva. Las del rango de la hélice/Kaplan resultaron rectas, con valores redondos en los extremos.

### 10.2 Método y precisión

- **Calibración** con las líneas de la cuadrícula (19 verticales y 26 horizontales). Error máximo de 1 píxel. Cada píxel equivale a 1,8 de ns y 0,0036 de relación (0,0007 de rendimiento).
- **Seguimiento automático** de cada curva columna por columna. Se ignoran la línea verde del ejercicio y los tramos tapados por etiquetas de texto (rendimiento de la Francis entre ns 280 y 400, D2/D1 entre 315 y 395), que se interpolan.
- **Ajuste** de un polinomio a cada curva o, en la hélice/Kaplan, una recta entre valores redondos de los extremos.
- **Validación:** las curvas digitalizadas se superpusieron al gráfico original para revisarlas visualmente (`digitalizacion/superposicion.png`).

Conversión de los ejes del gráfico (r es la relación adimensional del eje izquierdo):

| Magnitud | Conversión |
|---|---|
| Rendimiento η* | η* = 0,98 + (r − 2,4) × 0,2 |
| Ángulo α1* | α1* = (r − 2,2) × 100 grados |
| Álabes de la Francis | z = 18 + (r − 1,7) × 20 |
| Álabes de la hélice/Kaplan | z = 4 + (r − 0,4) × 10 |
| Relaciones (Dt/D1, D2/D1, U1*, B/D1, B/Dd, B/D, Ca²) | Se leen directamente en r |

### 10.3 Fórmulas de la hélice/Kaplan (fuente principal)

Válidas para 400 ≤ ns ≤ 900:

| Magnitud | Fórmula | Error frente a los puntos digitalizados |
|---|---|---|
| Número de álabes | z = 9,4 − 0,006·ns (de 7 en ns = 400 a 4 en ns = 900); redondear al entero | rms 0,05 álabes |
| B/D | B/D = 0,328 + 0,00008·ns (de 0,36 a 0,40) | rms 0,004 |
| Ca² | Ca² = 0,056 + 0,00036·ns (de 0,20 a 0,38) | rms 0,004 |
| Di/D | 0,4 a 0,5 (valor del gráfico, sin curva); por defecto 0,4 | — |
| Rendimiento η* | η* = −0,000701909·x^3 + 0,00969625·x^2 − 0,0526759·x + 1,06125, con x = ns/100 | rms 0,00032 |

### 10.4 Ajustes de la Francis y la Pelton

Con x = ns/100, en las unidades de cada magnitud:

| Curva | Rango de ns | Ajuste | Error rms |
|---|---|---|---|
| Rendimiento η* | 64–496 | −0,00055946·x^4 + 0,00808693·x^3 − 0,0479331·x^2 + 0,120988·x + 0,841545 | 0,0013 |
| Ángulo α1* (°) | 55–446 | 0,0581157·x^3 − 1,33963·x^2 + 9,97124·x + 4,92528 | 0,10° |
| Número de álabes z | 55–446 | −1,46597·x + 18,461 | 0,10 |
| Dt/D1 | 62–469 | 0,00661744·x^3 − 0,0798223·x^2 + 0,44579·x + 0,410249 | 0,0046 |
| ≈D2/D1 | 60–446 | 0,00206099·x^3 − 0,0537459·x^2 + 0,398725·x + 0,108323 | 0,0034 |
| U1* | 55–446 | 0,00281638·x^3 − 0,0312179·x^2 + 0,129352·x + 0,615946 | 0,0017 |
| B/D1 | 55–444 | 0,0113981·x^2 + 0,105505·x + 0,01367 | 0,0066 |
| B/Dd | 55–446 | 0,00237215·x^3 − 0,03143·x^2 + 0,187192·x − 0,0210305 | 0,0047 |

- **Rango:** las curvas de la Francis empiezan en el gráfico en ns ≈ 50, pero los tramos iniciales se cruzan con otras curvas, así que los ajustes cubren desde los valores indicados. Fuera de su rango, el aplicativo debe advertir en lugar de extrapolar.
- **Pelton de un inyector:** la curva de rendimiento es un arco estrecho (de unos 0,84 en ns ≈ 12 a 0,88 en ns ≈ 26–30). Se guardaron sus puntos, con precisión aproximada, sin ajuste.
- **Significado de símbolos:** el gráfico no aclara U1*, Dt ni Dd. Por la notación usual, U1* sería el coeficiente de velocidad periférica a la entrada, Dt el diámetro del tubo o de la garganta y Dd el diámetro del distribuidor, pero hay que confirmarlo en el libro.

### 10.5 Archivos

| Archivo | Contenido |
|---|---|
| `datos/aguera2001CurvasDisenoNs.csv` | Tabla de cada curva cada 10 de ns, en sus unidades, con el método usado |
| `datos/ajustesUnidadesReales.json` | Coeficientes de los ajustes, rangos y errores |
| `figuras/aguera2001CurvasDisenoNs.png` / `.svg` | Gráfico redibujado, sin marcas |
| `digitalizacion/` | Scripts (`digitalizar.py`, `procesar.py`), puntos digitalizados por curva y superposición de validación |

---

## 11. Bibliografía

- Agüera Soriano, J. (2001). *Mecánica de fluidos incompresibles y turbomáquinas hidráulicas*. Madrid: Editorial Ciencia 3. Fuente principal para la Kaplan: gráfico de relaciones de diseño contra la velocidad específica (`figuras/kaplanGraficoDisenoNs.png`), digitalizado en la sección 10. Falta indicar el capítulo y la página.

Pendientes de referencia:
- la tabla de selección por velocidad específica (sección 5.1);
- la tabla de z y Di/De de la Kaplan (sección 5.2);
- las proporciones de la cuchara Pelton y la fórmula del número de cucharas;
- la metodología del tubo de descarga (ecuaciones 24 a 26).
