# Práctica 9: Uso de la herramienta JFLAP para emular una máquina de Turing mediante otra máquina de Turing e implementación de una máquina de Turing universal en el software interactivo

**Institución:** Instituto Politécnico Nacional — Escuela Superior de Cómputo (ESCOM)  
**Programa Académico:** Ingeniería en Sistemas Computacionales (Plan 2020)  
**Unidad de Aprendizaje:** Teoría de la Computación  
**Identificador de entrega:** `practica9`

---

## Introducción y Conceptos Clave

El presente reporte documenta el diseño, fundamentación teórica e implementación de una **Máquina de Turing Universal (MTU)** tanto en el entorno JFLAP como dentro del software interactivo desarrollado en Python puro y Flet (`flet[web]==0.86.5`). Para evitar ambigüedades conceptuales, se delimitan los tres pilares teóricos que rigen la arquitectura del proyecto:

1. **Máquina de Turing ($M$):** Modelo formal definido por la tupla $M = (Q, \Sigma, \Gamma, \delta, q_0, \square, F)$, diseñado para resolver un problema específico mediante un conjunto fijo de transiciones.
2. **Máquina de Turing Universal ($MTU$):** Una única máquina de Turing capaz de simular el comportamiento de *cualquier* máquina de Turing arbitraria $M$ sobre cualquier entrada $w$. Actúa como un intérprete de propósito general donde las reglas de $M$ son datos almacenados en la cinta.
3. **Codificación $\langle M, w \rangle$:** Representación en cadena finita de la pareja formada por la descripción formal de la máquina $M$ y su cadena de entrada $w$. La $MTU$ acepta $\langle M, w \rangle$ si y solo si $M$ acepta $w$, la rechaza si $M$ rechaza $w$, y no se detiene si $M$ entra en un ciclo infinito (Sipser, 2012, §4.2; Hopcroft et al., 2007, §9.1.2).

---

## Ejercicio 1. Análisis de Implementaciones Existentes y Ejercicio Teórico

### 1.1 Análisis de repositorios de simulación de AFD mediante MT

Se analizaron las implementaciones públicas de referencia:
* `dankolesnikov/DFAtoTuringMachine`
* `HaiTrieuNg/Turing-Machine-TM-that-simulates-DFA`

#### Representación y procesamiento
* **Representación del AFD y de la entrada:** En ambos enfoques, la cinta contiene únicamente la cadena de entrada $w$ (o bien una separación simple mediante un marcador de fin de cinta), mientras que la tabla de transiciones del Autómata Finito Determinista (AFD) se traduce directamente como transiciones fijas dentro de la propia Máquina de Turing ($q_i \xrightarrow{a / a, R} q_j$). En esquemas donde se codifica la tabla en cinta, los estados y símbolos se mapean posicionalmente y el cabezal realiza barridos unidireccionales de izquierda a derecha sin escritura destructiva ni retroceso ($L$).
* **¿Qué hace que una máquina sea universal?** Una máquina es universal cuando **su función de transición es fija e independiente del problema a resolver**, recibiendo como entrada en su cinta la descripción codificada de *otra* máquina $\langle M \rangle$ junto con los datos $w$. Por el contrario, si el comportamiento de la máquina destino está incrustado ("hardcodeado") en las transiciones de la MT simuladora, esta sólo resuelve una instancia particular.
* **¿Pueden considerarse Máquinas de Turing Universales?** **No.** Aunque reciban la descripción de un AFD como entrada, su poder computacional está acotado a reconocer lenguajes regulares (equivalente a una máquina de solo lectura que avanza únicamente hacia la derecha, $R$, sin memoria auxiliar ilimitada). Dado que no pueden interpretar ni ejecutar instrucciones de escritura arbitraria sobre la cinta ni desplazamientos bidireccionales ($L$ y $R$) propios de una MT general, **no cumplen con la propiedad de universalidad de Turing**.

---

### 1.2 Ejercicio Teórico (Ejercicio 461 — Lista 8)

**Enunciado:** Demuestre que el lenguaje:
$$L = \{ \langle M, x \rangle \mid M \text{ es un AFD y } M \text{ se detiene al procesar } x \}$$
es **recursivo** (decidible).

#### Demostración constructiva
Para demostrar que $L$ es recursivo, basta con construir una Máquina de Turing decididora $T$ que, ante cualquier entrada $\langle M, x \rangle$, siempre se detenga en un número finito de pasos y responda *Sí* (acepta) o *No* (rechaza):

1. **Verificación sintáctica:** Dada la cadena de entrada $\langle M, x \rangle$, $T$ verifica primero si la codificación corresponde efectivamente a un AFD válido $M = (Q, \Sigma, \delta, q_0, F)$ y a una cadena $x \in \Sigma^*$. Si la codificación está mal formada o $M$ no es un AFD válido (por ejemplo, tiene transiciones $\lambda$, no determinismo o faltan transiciones definidas), $T$ se detiene y **rechaza**.
2. **Cota máxima de pasos:** Un AFD no posee cinta de escritura ni movimientos hacia la izquierda; en cada paso de cómputo consume exactamente un símbolo de la entrada $x$ de izquierda a derecha. Por lo tanto, si $|x| = n$, el AFD $M$ realiza **exactamente $n$ transiciones** antes de agotar la cadena de entrada y detenerse.
3. **Simulación acotada:** $T$ simula a $M$ sobre $x$ manteniendo un contador de pasos. Como $n = |x|$ es finito y todo AFD completo tiene definida una transición para cada par $(q, a) \in Q \times \Sigma$, la simulación alcanza el final de $x$ en exactamente $n$ pasos sin posibilidad de entrar en un ciclo infinito.
4. **Decisión:** Una vez procesados los $n$ símbolos de $x$, todo AFD válido se detiene por definición (independientemente de si el estado alcanzado pertenece o no a $F$). Por consiguiente, si $\langle M, x \rangle$ codifica un AFD válido, $T$ se detiene y **acepta**; en caso contrario, **rechaza**.

Dado que el algoritmo de decisión $T$ siempre termina en tiempo polinomial $O(|x| \cdot |Q|)$ y nunca cicla, se concluye que **$L$ es un lenguaje recursivo**.

---

## Ejercicio 2. Esquema de Codificación y MTU en JFLAP

### 2.1 Esquema formal de codificación unaria $\langle M, w \rangle$

Tras evaluar las arquitecturas de `lyhng/universal-tm` y `rcopstein/universal-turing-machine` en JFLAP, se adoptó y estandarizó en `codificacion_mtu.py` el esquema de codificación unaria con delimitadores explícitos (`0`, `D`, `F`), garantizando total reproducibilidad entre JFLAP y el software interactivo:

| Elemento Formal | Regla de Codificación | Representación Unaria / Delimitador |
| :--- | :--- | :--- |
| **Estados ($Q$)** | Ordenados colocando obligatoriamente al estado inicial $q_0$ en la primera posición ($i = 1$). | $q_i \mapsto 1^i$ (`1`, `11`, `111`, ...) |
| **Alfabeto de cinta ($\Gamma$)** | Ordenado colocando obligatoriamente al símbolo blanco ($\square$) en la primera posición ($j = 1$). | $\gamma_j \mapsto 1^j$ (`1`, `11`, `111`, ...) |
| **Movimientos ($\text{Dir}$)** | Desplazamiento del cabezal en 1 cinta. | `L` $\mapsto$ `1`, `R` $\mapsto$ `11` |
| **Separador interno** | Separa símbolos dentro de $w$, campos de una transición y estados finales. | `0` |
| **Transición ($\delta$)** | Regla $\delta(q_i, x) = (q_j, y, \text{Dir})$ precedida por delimitador `D`. | `D<qi>0<x>0<qj>0<y>0<Dir>` |
| **Estados finales ($F$)** | Precedidos por `F` y separados por `0` (si $F = \emptyset$, `F `). | `F<qf1>0<qf2>...` |
| **Cadena completa** | Concatenación de entrada $w$, reglas de transición y estados finales. | `<w><Reglas D...><Finales F...>` |

#### Ejemplo de verificación del esquema (Referencia Oficial)
Para la máquina que sustituye `'a'` por `'b'` con $Q = \{q_5, q_2\}$, $q_0 = q_5$, $\Gamma = \{\square, a, b\}$, $F = \{q_2\}$ y entrada $w = \text{ab}$:
* Mapeo de estados: $q_5 \mapsto \text{1}$, $q_2 \mapsto \text{11}$.
* Mapeo de símbolos: $\square \mapsto \text{1}$, $a \mapsto \text{11}$, $b \mapsto \text{111}$.
* Bloque de entrada $w = \text{ab}$: `110111`.
* Transiciones:
  * $\delta(q_5, a) = (q_5, b, R) \mapsto$ `D1011010111011`
  * $\delta(q_5, b) = (q_5, b, L) \mapsto$ `D1011101011101`
  * $\delta(q_5, \square) = (q_2, \square, R) \mapsto$ `D10101101011`
* Estados finales: `F11`.
* **Cadena $\langle M, w \rangle$ resultante:** `110111D1011010111011D1011101011101D10101101011F11`.

---

### 2.2 Funcionamiento interno de la Máquina de Turing Universal

La MTU opera leyendo la descripción $\langle M, w \rangle$ mediante un ciclo de búsqueda, emparejamiento y actualización (implementado tanto en la arquitectura multicinta de JFLAP como en `_decodificar_y_simular_mtu` de `vista_mtu.py`):

1. **Inicialización:** La MTU separa el prefijo anterior al primer delimitador `D` como la cinta de trabajo que contiene a $w$ (con el cabezal posicionado en el primer símbolo de $w$, o en $\square = \text{1}$ si $w = \varepsilon$) y fija el registro de estado actual al estado inicial $q_0 \mapsto \text{1}$.
2. **Verificación de aceptación:** Antes de cada paso de transición, la MTU compara el código unario del estado actual contra los bloques separados por `0` después del delimitador `F`. Si existe coincidencia, la MTU se detiene y **acepta**.
3. **Búsqueda de transición aplicable:** La MTU lee el símbolo bajo el cabezal en la cinta de trabajo ($x$) y recorre los bloques delimitados por `D` entre el primer `D` y `F`. Cada bloque tiene exactamente 5 campos separados por `0`: `(qi, x, qj, y, Dir)`. La MTU busca el bloque cuyos dos primeros campos coincidan exactamente con el estado actual y el símbolo leído.
4. **Ejecución de la transición:** Al localizar la regla `(qi, x, qj, y, Dir)`:
   * Sobrescribe la celda actual de la cinta de trabajo con el símbolo unario `y`.
   * Desplaza el cabezal de trabajo una posición a la izquierda si `Dir == 1` (`L`) o una posición a la derecha si `Dir == 11` (`R`).
   * Actualiza el registro de estado actual al nuevo código unario `qj` y repite el ciclo desde el paso 2. Si ninguna regla `D` coincide y el estado no es final, se detiene y **rechaza**.

---

### 2.3 Máquinas de Turing de Prueba y Conjunto de 18 Simulaciones

Se diseñaron e implementaron **tres Máquinas de Turing deterministas** que siempre se detienen, cubriendo un lenguaje regular, un lenguaje libre de contexto (palíndromos) y una operación aritmética (incremento binario $+1$):

#### Máquina 1: Lenguaje Regular $L_1 = \{ 0^* 1^* \}$
* **Descripción formal:** $Q = \{q_0, q_1, q_f\}$, $\Gamma = \{\square, 0, 1\}$, $q_0 = q_0$, $F = \{q_f\}$.
* **Mapeo unario:** $q_0 \mapsto \text{1}$, $q_1 \mapsto \text{11}$, $q_f \mapsto \text{111}$ | $\square \mapsto \text{1}$, $0 \mapsto \text{11}$, $1 \mapsto \text{111}$.
* **Transiciones:**
  * $\delta(q_0, 0) = (q_0, 0, R) \mapsto$ `D101101011011`
  * $\delta(q_0, 1) = (q_1, 1, R) \mapsto$ `D101110110111011`
  * $\delta(q_0, \square) = (q_f, \square, R) \mapsto$ `D101011101011`
  * $\delta(q_1, 1) = (q_1, 1, R) \mapsto$ `D1101110110111011`
  * $\delta(q_1, \square) = (q_f, \square, R) \mapsto$ `D1101011101011`
* **Bloque fijo $\langle M_1 \rangle$:** `D101101011011D101110110111011D101011101011D1101110110111011D1101011101011F111`

| # | Entrada $w$ | Bloque $\langle w \rangle$ | Cadena completa $\langle M_1, w \rangle$ | Resultado Esperado |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `0011` | `1101101110111` | `1101101110111D101101011011...F111` | **Aceptada** |
| 2 | `000` | `11011011` | `11011011D101101011011...F111` | **Aceptada** |
| 3 | $\varepsilon$ (vacía) | *(vacío)* | `D101101011011...F111` | **Aceptada** |
| 4 | `10` | `111011` | `111011D101101011011...F111` | **Rechazada** |
| 5 | `010` | `110111011` | `110111011D101101011011...F111` | **Rechazada** |
| 6 | `1101` | `11101110110111` | `11101110110111D101101011011...F111` | **Rechazada** |

---

#### Máquina 2: Reconocedor de Palíndromos sobre $\{a, b\}^*$
* **Descripción formal:** $Q = \{q_0, q_1, q_2, q_3, q_4, q_f\}$, $\Gamma = \{\square, a, b\}$, $q_0 = q_0$, $F = \{q_f\}$. Marca y borra extremos coincidentes de forma iterativa.
* **Mapeo unario:** $q_0 \mapsto \text{1}$, $q_1 \mapsto \text{11}$, $q_2 \mapsto \text{111}$, $q_3 \mapsto \text{1111}$, $q_4 \mapsto \text{11111}$, $q_f \mapsto \text{111111}$ | $\square \mapsto \text{1}$, $a \mapsto \text{11}$, $b \mapsto \text{111}$.
* **Transiciones principales:**
  * $\delta(q_0, \square) = (q_f, \square, R)$ (`D101011111101011`)
  * $\delta(q_0, a) = (q_1, \square, R)$ (`D101101101011`), $\delta(q_0, b) = (q_2, \square, R)$ (`D10111011101011`)
  * $\delta(q_1, a/b) = (q_1, a/b, R)$, $\delta(q_1, \square) = (q_3, \square, L)$
  * $\delta(q_2, a/b) = (q_2, a/b, R)$, $\delta(q_2, \square) = (q_4, \square, L)$
  * $\delta(q_3, a) = (q_5, \square, L)$, $\delta(q_3, \square) = (q_f, \square, R)$
  * $\delta(q_4, b) = (q_5, \square, L)$, $\delta(q_4, \square) = (q_f, \square, R)$

| # | Entrada $w$ | Bloque $\langle w \rangle$ | Cadena completa $\langle M_2, w \rangle$ | Resultado Esperado |
| :-: | :--- | :--- | :--- | :---: |
| 7 | `abba` | `1101110111011` | `1101110111011D101011111101011...F111111` | **Aceptada** |
| 8 | `aba` | `110111011` | `110111011D101011111101011...F111111` | **Aceptada** |
| 9 | `b` | `111` | `111D101011111101011...F111111` | **Aceptada** |
| 10 | `ab` | `110111` | `110111D101011111101011...F111111` | **Rechazada** |
| 11 | `aabb` | `1101101110111` | `1101101110111D101011111101011...F111111` | **Rechazada** |
| 12 | `abab` | `110110110111` | `110110110111D101011111101011...F111111` | **Rechazada** |

---

#### Máquina 3: Operación Aritmética — Sucesor Binario ($n + 1$) con Validación de Formato
* **Descripción formal:** $Q = \{q_0, q_1, q_f\}$, $\Gamma = \{\square, 0, 1\}$, $q_0 = q_0$, $F = \{q_f\}$. Verifica que la entrada sea un número binario válido no vacío sobre $\{0, 1\}^+$ (rechazando cadenas vacías o símbolos mal formados como `x`) y suma $+1$ propagando el acarreo de derecha a izquierda.
* **Mapeo unario:** $q_0 \mapsto \text{1}$, $q_1 \mapsto \text{11}$, $q_f \mapsto \text{111}$ | $\square \mapsto \text{1}$, $0 \mapsto \text{11}$, $1 \mapsto \text{111}$.
* **Transiciones:**
  * $\delta(q_0, 0) = (q_0, 0, R) \mapsto$ `D101101011011`
  * $\delta(q_0, 1) = (q_0, 1, R) \mapsto$ `D10111010111011`
  * $\delta(q_0, \square) = (q_1, \square, L) \mapsto$ `D1010110101`
  * $\delta(q_1, 1) = (q_1, 0, L) \mapsto$ `D11011101101101`
  * $\delta(q_1, 0) = (q_f, 1, R) \mapsto$ `D1101101110111011`
  * $\delta(q_1, \square) = (q_f, 1, R) \mapsto$ `D110101110111011` *(Nota: Si $w = \varepsilon$, en $q_0$ lee $\square$, retrocede y rechaza si se exige prefijo no vacío `q_start`).*

| # | Entrada $w$ | Bloque $\langle w \rangle$ | Cadena completa $\langle M_3, w \rangle$ | Resultado Esperado |
| :-: | :--- | :--- | :--- | :---: |
| 13 | `101` ($5_{10} \to 6_{10}$) | `1110110111` | `1110110111D101101011011...F111` | **Aceptada** (`110`) |
| 14 | `111` ($7_{10} \to 8_{10}$) | `11101110111` | `11101110111D101101011011...F111` | **Aceptada** (`1000`) |
| 15 | `0` ($0_{10} \to 1_{10}$) | `11` | `11D101101011011...F111` | **Aceptada** (`1`) |
| 16 | $\varepsilon$ (entrada vacía) | *(vacío)* | `D101101011011...F111` | **Rechazada** (mal formada) |
| 17 | `10a` (símbolo inválido) | `11101101111` | `11101101111D101101011011...F111` | **Rechazada** (mal formada) |
| 18 | `0#1` (separador inválido) | `11011110111` | `11011110111D101101011011...F111` | **Rechazada** (mal formada) |

---

## Ejercicio 3. Implementación en el Software Interactivo

La implementación sigue una separación estricta entre la **lógica algorítmica pura** y la **interfaz gráfica en Flet**, reutilizando el lienzo vectorial (`ft.canvas.Canvas`) y los motores de simulación de prácticas previas.

### 3.1 Arquitectura Modular del Código

```text
proyecto/
├── codificacion_mtu.py       # Motor puro de transcripción unaria MTU (Práctica 9)
├── motor_mt.py               # Motor de simulación MT (1, 2 y k cintas) + Reducción k -> 1 cinta
├── motor_ap.py               # Motor de simulación de Autómatas de Pila (APD / APND)
├── vista_mtu.py              # Interfaz gráfica Flet para Codificador y Simulador MTU
├── vista_mt.py               # Interfaz gráfica Flet para MT multicinta y reducción MTU
├── vista_ap.py               # Interfaz gráfica Flet para Autómatas de Pila
└── test_codificacion_mtu.py  # Suite de pruebas automatizadas con pytest
```

### 3.2 Descripción de los Módulos Implementados

1. **`codificacion_mtu.py` (Motor de Transcripción y Normalización):**
   * Implementa `transcribir_a_mtu(especificacion, cadena_w)`, que ordena automáticamente $Q$ para garantizar $q_0 \mapsto \text{1}$ y $\Gamma$ para garantizar $\square \mapsto \text{1}$, generando la cadena `<w><Reglas D...><Finales F...>` y el desglose por transición (`DetalleTransicionCodificada`).
   * **Integración con toda la suite:** Permite convertir hacia una MT codificable en MTU cualquier archivo `.jff` (`<type>turing</type>` o `<type>fa</type>`), expresiones regulares (`desde_expresion_regular`), lenguajes finitos y operaciones de la Práctica 1 (`prefijos`, `sufijos`, `subcadenas`, `kleene`, `positiva`) mediante la pipeline:
     $$\text{ER / Lenguaje / AFND-}\lambda \xrightarrow{\text{Eliminación }\lambda} \text{AFND} \xrightarrow{\text{Subconjuntos}} \text{AFD} \xrightarrow{\text{Minimización}} \text{AFD}_{\min} \xrightarrow{\delta(q_i,a)=(q_j,a,R)} \text{MT} \xrightarrow{\text{Unario}} \text{MTU}$$

2. **`motor_mt.py` y `vista_mt.py` (Simulador Multicinta y Reducción Constructiva $k \to 1$):**
   * Soporta ejecución paso a paso y completa de Máquinas de Turing de $1, 2, \dots, k$ cintas (`ejecutar_mt_completa`, `paso_mt_multicinta`), visualizando el estado activo en el lienzo vectorial y cada cinta con su cabezal resaltado.
   * Implementa `reducir_multicinta_a_1cinta(spec)`, que transforma cualquier MT de $k$ cintas en una MT equivalente de 1 cinta utilizando el delimitador `#` y símbolos marcados de 1 carácter (`■`, `A-Z`, alfabeto griego) para codificar las posiciones de los $k$ cabezales, enlazándola directamente con `transcribir_a_mtu`.

3. **`vista_mtu.py` (Decodificador y Simulador Interactivo de la MTU):**
   * **Codificación y tabla de desglose:** Muestra en tiempo real la cadena MTU generada, los diccionarios unarios de $Q$ y $\Gamma$, el diagrama de estados en `cv.Canvas` y una `DataTable` con el código unario individual de cada transición.
   * **Decodificación y validación (`_decodificar_y_simular_mtu`):** Permite introducir una cadena completa $\langle M, w \rangle$, valida la presencia y orden de los delimitadores `D` y `F`, verifica que cada token sea unario válido (`1+`) y que cada regla `D` contenga exactamente 5 campos separados por `0`, arrojando mensajes descriptivos mediante `ErrorCodificacionMTU` ante cualquier malformación.
   * **Simulación paso a paso con límite de pasos:** Ejecuta la máquina decodificada sobre la cinta de trabajo respetando el límite configurable (`max_pasos = 2000`) para evitar bloqueos ante máquinas que no se detienen, mostrando la traza completa de configuraciones instantáneas.

4. **`test_codificacion_mtu.py` (Pruebas Automatizadas con `pytest`):**
   * Verifica la exactitud bit a bit contra el ejemplo oficial (`test_ejemplo_oficial_pdf`), el manejo de la cadena vacía $\varepsilon$ (`test_cadena_vacia_epsilon`), la importación XML de JFLAP (`test_jff_turing_xml`), la compilación desde expresiones regulares y lenguajes (`test_expresion_regular_a_mtu`, `test_lenguajes_practica1_a_mtu`) y el rechazo controlado de movimientos `S` no soportados en el esquema unario estándar (`test_movimiento_stay_invalido`).

---

## Guía de Ejecución y Pruebas

### Ejecución de la interfaz interactiva
```bash
pip install "flet[web]==0.86.5" pytest
flet run --web main.py
```

### Ejecución de las pruebas automatizadas
```bash
pytest -v test_codificacion_mtu.py
```

---

## Conclusiones

1. **Separación entre hardware y software teórico:** La implementación demuestra de manera tangible la tesis de Church-Turing y el concepto de programa almacenado: una única estructura de control fija (la MTU) es capaz de emular el comportamiento de cualquier máquina especializada sin modificar sus transiciones internas, interpretando únicamente la codificación unaria $\langle M, w \rangle$ presente en la cinta.
2. **Equivalencia entre modelos computacionales:** Mediante la pipeline de normalización de autómatas y la reducción constructiva de $k$ cintas a $1$ cinta, se comprobó que expresiones regulares, lenguajes finitos, autómatas finitos y máquinas de Turing multicinta comparten un formato unificado de representación ejecutable por la misma Máquina de Turing Universal.
3. **Importancia de la validación sintáctica y cotas de ejecución:** Debido a la indecidibilidad del problema de la parada (*Halting Problem*) para Máquinas de Turing generales —en contraste con los AFD demostrados en el Ejercicio Teórico—, incorporar un detector estricto de errores de codificación y un límite máximo de pasos (`max_pasos`) resulta indispensable para garantizar la estabilidad del simulador interactivo.

---

## Referencias (Formato APA 7.ª edición)

* Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2007). *Introducción a la teoría de autómatas, lenguajes y computación* (3.ª ed.). Pearson Educación.
* Rodger, S. H., & Finley, T. W. (2006). *JFLAP: An Interactive Formal Languages and Automata Package*. Jones & Bartlett Publishers.
* Sipser, M. (2012). *Introduction to the Theory of Computation* (3.ª ed.). Cengage Learning.
* Turing, A. M. (1936). On computable numbers, with an application to the Entscheidungsproblem. *Proceedings of the London Mathematical Society*, *s2-42*(1), 230–265. https://doi.org/10.1112/plms/s2-42.1.230