# Práctica 1: "Operaciones Básicas sobre Lenguajes"
## Datos del Equipo
* **Carrera:** Ingeniería en Sistemas Computacionales
* **Unidad de Aprendizaje:** Teoría de la computación
* **Grupo:** 4CM4
* **Integrantes:**
  * Garcia Castillo Mario, 2025630545
  * Navarro Dominguez Antonio, 2025630725

---

## Índice de la Práctica
### Ejercicio 1: Control de versiones con Git y GitHub
* **Evidencias:** Puedes consultar las capturas de pantalla del historial del repositorio y el Pull Request:
  * [Captura de Git Log](evidencias/git/git-log.png)
  * [Captura de Pull Request Fusionado](evidencias/git/pull-request.png)

#### Parte A: Investigación
* **Documento:** [Investigacion-E1](docs/01-investigacion.md)

#### Parte C: Los tres entornos de Python
* **Documento:** [Justificación de entornos](docs/01-entorno.md)

### Ejercicio 2: Investigacion: qué es la Teoría de la Computación
* **Documento:** [Investigacion-E2](docs/02-investigacion.md)


### Ejercicio 3: Estado del arte: cinco artículos
* **Documento:** [Estado-del-arte-E3](docs/03-estado-del-arte.md)

### Ejercicio 4: Autómatas finitos en JFLAP
* **Documento:** [Automatas JFLAP](docs/04-automatas.md)

### Ejercicio 5: Aplicación con interfaz gráfica
* **Documento Explicativo:** [App en Python con Flat](docs/05-aplicacion.md)

### Bibliogarfías:
* Puede consultar todas las fuentes consultadas para la elaboración de la práctica en: [Bibliografías](docs/bibliografia.md)

---

# Práctica 2: "Autómatas Finitos No Deterministas (AFND) y Simulación de AFD con Interfaz Gráfica"

---

## Índice de la Práctica 2
### Ejercicio 1: Entorno de trabajo y flujo de ramas
* **Documento:** [Justificación del Entorno y Flujo de Ramas](docs/01-entorno.md#práctica-2-flujo-de-ramas-e-integración-continua-con-github-actions)
* **Workflow CI:** [.github/workflows/pruebas.yml](.github/workflows/pruebas.yml)
* **Evidencias:** Puedes consultar las capturas de pantalla del historial del repositorio y los Pull Requests:
  * [Captura de Git Log](evidencias/git/git-log.png)
  * [Captura de Pull Request](evidencias/git/pull-request.png)

### Ejercicio 2: AFND y AFND-λ en JFLAP y Conversiones
* **Documento:** [Clasificación, Simulación y Conversiones JFLAP](docs/02-jflap.md)
* **Autómatas:**
  * [Lista 2 (AFD)](automatas/lista2-afd/)
  * [Lista 3 (AFND)](automatas/lista3-afnd/)
  * [Lista 3 (AFND-λ)](automatas/lista3-afnd-lambda/)
  * [Conversiones a AFD](automatas/conversiones/)

### Ejercicio 3: Simulador de autómatas con interfaz gráfica
* **Documento:** [Arquitectura del Simulador y Especificación Técnica](docs/03-simulador.md)
* **Código Fuente del Núcleo y Formatos:**
  * [Motor Formal de Autómatas](src/automata.py)
  * [Serializador Multiformato (.jff, .json, .xml)](src/formatos.py)
  * [Interfaz Gráfica en Flet](src/gui_simulador.py)
  * [Módulo de Integración No Destructiva](src/integracion.py)

### Ejercicio 4: Investigación teórica y estado del arte
* **Documento:** [Monografía Teórica, Rabin & Scott (1959) y Artículos Recientes](docs/04-investigacion.md)

### Ejercicio 5: Del artículo al autómata
* **Documento:** [Modelado Formal de Pac-Man Extendido](docs/05-del-articulo-al-automata.md)
* **Autómata de la Aplicación:** [pacman_extended.jff](automatas/aplicacion/pacman_extended.jff)
* **Propuesta de Investigación (5.3):** [Propuesta de Artículo](docs/propuesta.md)

### Bibliografías:
* Puede consultar todas las fuentes consultadas para la elaboración de la práctica 2 en: [Bibliografías 2](docs/bibliografia2.md) y en [Referencias Bibliográficas Generales](REFERENCIAS_BIBLIOGRAFICAS.md)

---

## Instrucciones para Levantar el Entorno y Ejecutar Pruebas

### 1. Ejecución de la Suite de Pruebas Automatizadas
Para ejecutar todas las pruebas unitarias y de integración:
```bash
pytest
```
*O con reporte detallado:*
```bash
pytest -v
```

### 2. Ejecutar la Aplicación Interactiva
Para iniciar la suite integrada (conmuta entre la calculadora de cadenas de P1 y el simulador de autómatas de P2):
```bash
python src/integracion.py
```
O para ejecutar el simulador de autómatas de forma independiente:
```bash
python src/gui_simulador.py
```

### 3. Convención de Transiciones Lambda (λ)
En todos los formatos serializados (`.jff`, `.json`, `.xml`) y en las entradas interactivas, la transición nula/lambda se representa canónicamente como la **cadena vacía `""`** (o el nodo `<read/>` vacío en `.jff`). El lector del sistema también admite de forma flexible las cadenas `"lambda"`, `"epsilon"`, `"λ"` y `"ε"`.

---

# Práctica 3: "Extensión de Software para Simular Autómatas No Deterministas, AFN con Transiciones Lambda y Minimización de AFD"

* **Fecha Límite de Entrega:** Miércoles 4 de noviembre de 2026.
* **Etiqueta Git de Entrega:** `practica3`

---

## Índice de la Práctica 3

### Ejercicio 1: Conversión de AFD a Expresiones Regulares en JFLAP
* **Documento:** [01-afd-a-er-jflap.md](docs/practica3/01-afd-a-er-jflap.md)
* **Autómatas y Expresiones:** [automatas/practica3/afd-a-er/](automatas/practica3/afd-a-er/)

### Ejercicio 2: Extensión del Software Interactivo (Arquitectura Modular)
* **Documento Técnico:** [02-software.md](docs/practica3/02-software.md)
* **Casos de Prueba Oficiales (.jff de Lista 3):** [automatas/practica3/casos-de-prueba/](automatas/practica3/casos-de-prueba/)
* **Módulos Desarrollados (Un Archivo `.py` por Función):**
  * [`src/cerradura_lambda.py`](src/cerradura_lambda.py): Cálculo de cerradura $\lambda$ individual y global con bitácora paso a paso.
  * [`src/simulacion_directa.py`](src/simulacion_directa.py): Simulación directa de AFN-$\lambda$ detallando estados antes y después de aplicar cerradura $\lambda$.
  * [`src/eliminacion_lambda.py`](src/eliminacion_lambda.py): Transformación formal a AFN sin transiciones $\lambda$, detallando transiciones añadidas y estados promovidos a aceptación.
  * [`src/construccion_subconjuntos.py`](src/construccion_subconjuntos.py): Construcción de subconjuntos alcanzables (AFN $\to$ AFD), tabla de transiciones y justificación de aceptación.
  * [`src/eliminacion_inaccesibles.py`](src/eliminacion_inaccesibles.py): Poda formal de estados no alcanzables mediante búsqueda BFS.
  * [`src/minimizacion_afd.py`](src/minimizacion_afd.py): Minimización de AFD por refinamiento de particiones (Moore/Hopcroft) con particiones por ronda.
  * [`src/equivalencia_afd.py`](src/equivalencia_afd.py): Decisión de equivalencia entre dos AFD mediante isomorfismo de sus autómatas mínimos cocientes.
  * [`src/validacion_lotes.py`](src/validacion_lotes.py): Procesamiento masivo de cadenas desde archivo de texto con métricas estadísticas.
  * [`src/guardar_informe_lote.py`](src/guardar_informe_lote.py): Exportación de informes tabulares consolidados.

### Ejercicio 3: Documentación Formal de los Algoritmos
* **Documento:** [03-algoritmos.md](docs/practica3/03-algoritmos.md)
* **Referencias Bibliográficas Académicas (con DOI y APA 7):** [REFERENCIAS_BIBLIOGRAFICAS.md](REFERENCIAS_BIBLIOGRAFICAS.md)

---

## Instrucciones de Uso de las Funciones Nuevas (Práctica 3)

### 1. Importación Modular Directa en Python
Cada función puede ser importada e invocada independientemente en scripts o menús interactivos:
```python
from formatos import FormatosAutomata
from cerradura_lambda import calcular_cerradura_lambda
from simulacion_directa import simular_afn_lambda_directo
from eliminacion_lambda import transformar_afn_sin_lambda_detallado
from construccion_subconjuntos import construccion_subconjuntos_detallada
from minimizacion_afd import minimizar_afd_detallado
from equivalencia_afd import son_equivalentes
from validacion_lotes import procesar_lote_cadenas
from guardar_informe_lote import guardar_informe_lote

# Cargar autómata desde archivo JFLAP .jff
auto = FormatosAutomata.cargar_jff("automatas/practica3/casos-de-prueba/199.jff")

# 2.1 Cerradura lambda y simulación directa
cerradura = calcular_cerradura_lambda(auto, estado="q0")
aceptada, traza = simular_afn_lambda_directo(auto, "010")

# 2.2 Eliminación de transiciones lambda
afn_sin_l, rep_l = transformar_afn_sin_lambda_detallado(auto)

# 2.3 Construcción de subconjuntos alcanzables
afd, rep_sub = construccion_subconjuntos_detallada(afn_sin_l)

# 2.4 Minimización por particiones y equivalencia
afd_min, rep_min = minimizar_afd_detallado(afd)
son_equiv, msg = son_equivalentes(afd, afd_min)

# 2.5 Validación por lotes e informe
res_lote = procesar_lote_cadenas(afd_min, "cadenas.txt")
guardar_informe_lote(res_lote, "informe_salida.txt")
```

### 2. Ejecución de Pruebas Automatizadas
Para verificar el 100 % de los casos de prueba de la Lista 3 (ejercicios 151 a 157, 191 a 194, 196 a 200 y 260 a 263):
```bash
python -m pytest tests/test_algoritmos_p3.py -v
```
O para ejecutar la suite completa del repositorio:
```bash
python -m pytest tests/ -q
```

---

# Práctica 4: "Uso de las Expresiones Regulares y Extensión de Software para Convertir Expresiones Regulares (Teorema de Kleene Bidireccional y Validadores)"

* **Fecha Límite de Entrega:** (consultar con el profesor)
* **Etiqueta Git de Entrega:** `practica4`

---

## Índice de la Práctica 4

### Ejercicio 1: Monografía de Investigación — Expresiones Regulares
* **Documento:** [01-investigacion.md](docs/practica4/01-investigacion.md)
* Contenido: Definición formal (jerarquía de Chomsky, Teorema de Kleene), leyes algebraicas, Lema de Bombeo aplicado a referencias hacia atrás $(a^*)b\backslash 1$, y cinco aplicaciones prácticas.

### Ejercicio 2: De Expresión Regular a Autómata (Thompson + Hopcroft)
* **Documento Técnico:** [02-er-a-automata.md](docs/practica4/02-er-a-automata.md)
* **Módulos Desarrollados:**
  * [`src/parser_er.py`](src/parser_er.py): Tokenizer, AST sintáctico con precedencia (* > concat > +).
  * [`src/er_a_automata.py`](src/er_a_automata.py): Construcción inductiva de Thompson + pipeline a AFD mínimo + alias de integración.
* **Casos Cubiertos:** Lista 3 (241–253) y Lista 4 (272, 273, 278).

### Ejercicio 3: De Autómata a Expresión Regular (GNFA)
* **Documento Técnico:** [03-automata-a-er.md](docs/practica4/03-automata-a-er.md)
* **Módulo Desarrollado:**
  * [`src/automata_a_er.py`](src/automata_a_er.py): Eliminación progresiva de estados en GNFA con simplificación algebraica.
* **Casos Cubiertos:** Lista 3 (254–258) y Lista 4 (276, 277). Verificación formal de equivalencia contra expresiones de P3.

### Ejercicio 4: Validadores de Patrones Reales
* **Documento Técnico:** [04-validadores.md](docs/practica4/04-validadores.md)
* **Módulo Desarrollado:**
  * [`src/validadores.py`](src/validadores.py): 3 validadores formales (Email, Teléfono México 10 dígitos, URL). Generadores con ≥ 170 casos válidos e inválidos cada uno (semilla fija 42).
* **Suite de Pruebas:** [`tests/test_validadores.py`](tests/test_validadores.py) — 100% de congruencia con `re.fullmatch` sobre ≥ 500 cadenas.

### Pruebas Adicionales — Casos Oficiales P4:
* **Suite:** [`tests/test_casos_oficiales_p4.py`](tests/test_casos_oficiales_p4.py)
* Cubre: 28 pruebas parametrizadas sobre Lista 3 (241–253), Lista 4 (272, 273, 278) y los 5 autómatas de P3 (Ejercicio 3).

### Bibliografías:
* Consultar referencias en: [REFERENCIAS_BIBLIOGRAFICAS.md](REFERENCIAS_BIBLIOGRAFICAS.md)

---

## Instrucciones de Uso — Nuevas Funciones (Práctica 4)

### 1. Compilar una Expresión Regular
```python
from er_a_automata import er_a_afnd_lambda, er_a_afd_minimo
auto_thompson = er_a_afnd_lambda("(a+b)*ab")
afd_minimo    = er_a_afd_minimo("(a+b)*ab")
```

### 2. Convertir un Autómata a Expresión Regular
```python
from automata_a_er import automata_a_expresion_regular
er, historial = automata_a_expresion_regular(afd_minimo)
print(er)
```

### 3. Validar patrones reales
```python
from validadores import obtener_todos_los_validadores
for v in obtener_todos_los_validadores():
    print(v.nombre, "→", v.er_formal)
```

### 4. Ejecutar todas las pruebas
```bash
pytest -v
```

---

# Práctica 9: "Uso de la herramienta JFLAP para emular una máquina de Turing mediante otra máquina de Turing e implementación de una máquina de Turing universal en el software interactivo"

* **Etiqueta Git de Entrega:** `practica9`
* **Carpeta de Documentación y Evidencias:** [`PRACTICA_9/`](PRACTICA_9/)

---

## Índice de la Práctica 9

### Documentación Completa de la Práctica
* **Reporte Técnico Integral (Ejercicios 1, 2 y 3):** [`PRACTICA_9/practica9_mtu_reporte.md`](PRACTICA_9/practica9_mtu_reporte.md)
  * **Ejercicio 1:** Análisis comparativo de simuladores de AFD mediante MT (`DFAtoTuringMachine` y `Turing-Machine-TM-that-simulates-DFA`), criterio de universalidad y demostración formal del **Ejercicio 461 (Lista 8)** sobre la decidibilidad de $L = \{\langle M, x \rangle \mid M \text{ es un AFD y } M \text{ se detiene al procesar } x\}$.
  * **Ejercicio 2:** Esquema formal de codificación unaria $\langle M, w \rangle$ con delimitadores (`0`, `D`, `F`), explicación del ciclo de lectura/emparejamiento/ejecución de la MTU en JFLAP y tabla con las **18 simulaciones** (3 máquinas distintas: lenguaje regular $0^*1^*$, palíndromos y sucesor binario $+1$, con 3 cadenas aceptadas y 3 rechazadas cada una).
  * **Ejercicio 3:** Arquitectura modular del codificador, decodificador y simulador de la MTU en Python y Flet (`flet[web]==0.86.5`).

### Módulos Desarrollados y Artefactos
* **Archivos y Evidencias en [`PRACTICA_9/`](PRACTICA_9/):**
  * Archivos `.jff` de la Máquina de Turing Universal y de las tres máquinas de prueba.
  * Archivo `.txt` con las 18 codificaciones completas $\langle M, w \rangle$ y capturas de ejecución en JFLAP y en el simulador interactivo.
* **Código Fuente del Motor y la Interfaz:**
  * [`codificacion_mtu.py`](codificacion_mtu.py): Motor puro de transcripción unaria MTU (`transcribir_a_mtu`), importación de archivos `.jff` (`<type>turing</type>` y `<type>fa</type>`) e integración directa con expresiones regulares y lenguajes de prácticas anteriores.
  * [`motor_mt.py`](motor_mt.py): Motor de simulación paso a paso para Máquinas de Turing de $1, 2, \dots, k$ cintas y algoritmo de reducción constructiva de $k$ cintas a $1$ cinta (`reducir_multicinta_a_1cinta`).
  * [`motor_ap.py`](motor_ap.py): Motor de simulación de Autómatas de Pila (APD / APND) con soporte JFLAP (`<type>pda</type>`).
  * [`vista_mtu.py`](vista_mtu.py): Interfaz gráfica en Flet del codificador unario, tabla de transiciones, lienzo vectorial (`cv.Canvas`), validador sintáctico y simulador paso a paso de la MTU.
  * [`vista_mt.py`](vista_mt.py): Interfaz gráfica en Flet del simulador de MT multicinta y reductor a MTU.
  * [`vista_ap.py`](vista_ap.py): Interfaz gráfica en Flet del simulador de Autómatas de Pila.
  * [`test_codificacion_mtu.py`](test_codificacion_mtu.py): Suite de pruebas automatizadas con `pytest`.

---

## Instrucciones de Uso — Nuevas Funciones (Práctica 9)

### 1. Codificar una Máquina de Turing (o Autómata / ER) a formato MTU en Python
```python
from codificacion_mtu import (
    ejemplo_oficial_pdf,
    cargar_jff_para_mtu,
    desde_expresion_regular,
    transcribir_a_mtu,
)

# 1. Codificar el ejemplo oficial de referencia con w = "ab"
spec, w = ejemplo_oficial_pdf()
resultado = transcribir_a_mtu(spec, cadena_w=w)
print("Cadena MTU:", resultado.cadena_mtu)
# Salida: 110111D1011010111011D1011101011101D10101101011F11

# 2. Importar directamente un archivo .jff de JFLAP y transcribirlo
spec_jff = cargar_jff_para_mtu("PRACTICA_9/maquina_turing.jff")
res_jff = transcribir_a_mtu(spec_jff, cadena_w="0011")

# 3. Compilar una Expresión Regular a AFD mínimo -> MT -> MTU
spec_er = desde_expresion_regular("(a+b)*abb")
res_er = transcribir_a_mtu(spec_er, cadena_w="aabb")
```

### 2. Reducir una MT Multicinta ($k \ge 2$) a 1 Cinta y Codificarla
```python
from motor_mt import ejemplo_mt_doble_cinta, reducir_multicinta_a_1cinta
from codificacion_mtu import transcribir_a_mtu

spec_2c, entradas = ejemplo_mt_doble_cinta()
spec_1c = reducir_multicinta_a_1cinta(spec_2c)
res_mtu = transcribir_a_mtu(spec_1c, cadena_w=entradas[0])
print(res_mtu.cadena_mtu)
```

### 3. Ejecutar la Aplicación Interactiva (Flet)
Para abrir el codificador y simulador de la Máquina de Turing Universal en el navegador:
```bash
pip install "flet[web]==0.86.5" pytest
flet run --web main.py
```

### 4. Ejecutar las Pruebas Automatizadas de la Práctica 9
```bash
pytest -v test_codificacion_mtu.py
```