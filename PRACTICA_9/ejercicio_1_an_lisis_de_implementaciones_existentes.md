# Práctica 9: Máquinas de Turing Universales
## Ejercicio 1. Análisis de implementaciones existentes

En este documento se presenta el análisis de dos implementaciones públicas de Máquinas de Turing (MT) diseñadas para simular el comportamiento de Autómatas Finitos Deterministas (AFD):

1. **Repositorio 1:** `dankolesnikov/DFAtoTuringMachine`
2. **Repositorio 2:** `HaiTrieuNg/Turing-Machine-TM-that-simulates-DFA`

---

## 1. Análisis de representación y procesamiento (AFD y entrada $w$)

Al revisar la documentación (`README.md`) de ambos repositorios, se observa que comparten casi en su totalidad la misma arquitectura de codificación y funcionamiento, operando en **modo transductor** dentro de JFLAP (es decir, escriben explícitamente una salida `A` de aceptación o `R` de rechazo en la cinta al finalizar).

### A. Esquema de codificación en la cinta
Ambos proyectos utilizan una **codificación unaria** (secuencias de unos `1`) separada por ceros `0` y delimitadores alfabéticos (`D` y `F`), dividida en tres secciones contiguas sobre la cinta de entrada:

1. **Cadena de entrada ($w$):**
   * Cada símbolo del alfabeto $\Sigma$ se codifica en unario ($a \rightarrow 1$, $b \rightarrow 11$, $c \rightarrow 111$, etc.) y se separa del siguiente mediante un `0`.
   * *Nota:* Si la entrada es la cadena vacía ($\lambda$), esta sección queda vacía y la cadena comienza directamente con la letra `D`.
2. **Función de transición ($\delta$):**
   * Los estados $Q$ se codifican en unario. El estado inicial $q_0$ siempre se asigna al código `1` (de modo que la máquina sabe dónde iniciar sin necesidad de declararlo explícitamente). Los demás estados reciben `11`, `111`, etc.
   * Cada regla de transición $\delta(q_i, x) = q_j$ comienza con el delimitador **`D`** y contiene tres bloques unarios separados por `0`:
     $$\text{D}\langle \text{estado actual} \rangle\text{0}\langle \text{símbolo leído} \rangle\text{0}\langle \text{estado siguiente} \rangle$$
   * Las transiciones pueden aparecer en cualquier orden y no es necesario declarar explícitamente los conjuntos $Q$ o $\Sigma$, ya que están implícitos en las reglas.
3. **Estados de aceptación ($F$):**
   * Esta sección inicia con el delimitador **`F`**, seguido de los códigos unarios de los estados finales separados por `0` (por ejemplo, `F1011` indica que los estados codificados como `1` y `11` son de aceptación). Si $F = \emptyset$, el marcador `F` se mantiene sin códigos posteriores.

**Ejemplo de cadena completa en la cinta:**
$$\underbrace{1101101}_{w = bba}\underbrace{D101101D101011\dots}_{\delta}\underbrace{F1011}_{F}$$

### B. Mecanismo de procesamiento de la máquina
El flujo de ejecución de estas Máquinas de Turing sigue un ciclo determinista de lectura y búsqueda:

1. **Inicialización:** La MT asume implícitamente que el estado actual del AFD simulado es `1` ($q_0$).
2. **Lectura de símbolo:** La cabeza lectora toma el primer bloque unario disponible en la sección de la entrada $w$ (marcándolo o borrándolo para indicar que ya fue consumido).
3. **Búsqueda de transición:** La cabeza se desplaza hacia la derecha hasta la sección de transiciones (`D...`), comparando bloque por bloque hasta encontrar una regla cuyo **estado actual** coincida con el estado almacenado y cuyo **símbolo de lectura** coincida con el símbolo recién extraído de $w$.
4. **Actualización de estado:** Una vez localizada la transición aplicable, la MT toma el tercer bloque (**estado siguiente**) y lo establece como el nuevo estado actual del AFD.
5. **Iteración y verificación final:** El ciclo se repite hasta que no queden símbolos por leer en la sección $w$. En ese momento, la cabeza se desplaza hasta el marcador **`F`** y compara el último estado alcanzado con la lista de estados de aceptación:
   * Si hay coincidencia, borra/limpia la salida y escribe **`A`** (*Accept*).
   * Si no hay coincidencia, escribe **`R`** (*Reject*).

---

## 2. Preguntas de análisis

### ¿Qué hace que una máquina sea universal? ¿Recibe la descripción de otra máquina como entrada o tiene el comportamiento fijo en sus transiciones?

Una máquina es **universal** cuando posee la capacidad computacional de simular la ejecución de **cualquier otra Máquina de Turing arbitraria** $M$ sobre cualquier entrada $w$, utilizando una única estructura fija de estados y transiciones (Sipser, 2012).

* **Recepción dinámica de la máquina:** Una Máquina de Turing Universal (MTU) **recibe la descripción completa de otra máquina como parte de su entrada** en la cinta, bajo la forma codificada $\langle M, w \rangle$.
* **Comportamiento fijo vs. comportamiento simulado:** Aunque la MTU tiene un conjunto fijo de transiciones internas, dichas transiciones no están diseñadas para resolver un problema específico (como reconocer un lenguaje regular o sumar números), sino que actúan como un **intérprete**. Las transiciones fijas de la MTU le permiten leer, decodificar y ejecutar paso a paso las reglas descritas en $\langle M \rangle$ sobre los datos $w$, reproduciendo exactamente el mismo resultado que obtendría $M$ (acepta si $M$ acepta, rechaza si $M$ rechaza y cicla si $M$ no se detiene).

---

### ¿Pueden considerarse máquinas de Turing universales? Compare sus funciones con las de una MTU y concluya con un sí o un no justificado.

#### Comparación funcional

| Característica | Implementaciones analizadas (Simulador de AFD) | Máquina de Turing Universal (MTU) |
| :--- | :--- | :--- |
| **Modelo que recibe como entrada** | Únicamente Autómatas Finitos Deterministas ($\langle \text{AFD}, w \rangle$). | Cualquier Máquina de Turing ($\langle M, w \rangle$). |
| **Capacidad de escritura en cinta simulada** | **Nula.** Solo lee los símbolos de $w$ secuencialmente de izquierda a derecha. | **Total.** Puede sobrescribir símbolos en cualquier celda de la cinta simulada. |
| **Movimiento de la cabeza simulada** | **Unidireccional.** Solo avanza hacia el siguiente símbolo de $w$ (no puede retroceder). | **Bidireccional.** Puede mover la cabeza simulada a la izquierda (`L`), derecha (`R`) o mantenerla (`S`). |
| **Memoria disponible para el modelo simulado** | **Finita.** Limitada estrictamente al número de estados $Q$ del AFD; no usa la cinta como memoria auxiliar. | **Ilimitada.** Utiliza la cinta como memoria infinita de lectura/escritura durante el cómputo. |
| **Poder computacional (Jerarquía de Chomsky)** | Solo decide **lenguajes regulares** (Tipo 3). | Reconoce **lenguajes recursivamente enumerables** (Tipo 0); es Turing-completa. |

#### Conclusión
**No.** Las máquinas de los repositorios analizados **no pueden considerarse Máquinas de Turing Universales**.

**Justificación:** 
Para que una máquina sea universal debe ser capaz de simular cualquier modelo de cómputo equivalente a una Máquina de Turing (es decir, alcanzar la completitud de Turing). Las implementaciones de Kolesnikov y HaiTrieuNg son intérpretes especializados únicamente en **Autómatas Finitos Deterministas**: carecen de mecanismos en su codificación y en su lógica de transición para simular movimientos hacia la izquierda de la cabeza lectora o la modificación dinámica de la cinta de trabajo. Al restringirse exclusivamente a máquinas de memoria finita, sólo pueden simular el reconocimiento de lenguajes regulares y son incapaces de ejecutar algoritmos generales o simular otras Máquinas de Turing.

---

## Referencias

* Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2007). *Introducción a la teoría de autómatas, lenguajes y computación* (3.ª ed.). Pearson Educación.
* Kolesnikov, D. (s.f.). *DFAtoTuringMachine* [Repositorio de GitHub]. GitHub. https://github.com/dankolesnikov/DFAtoTuringMachine
* Nguyen, H. T. (s.f.). *Turing-Machine-TM-that-simulates-DFA* [Repositorio de GitHub]. GitHub. https://github.com/HaiTrieuNg/Turing-Machine-TM-that-simulates-DFA
* Sipser, M. (2012). *Introduction to the Theory of Computation* (3.ª ed.). Cengage Learning.