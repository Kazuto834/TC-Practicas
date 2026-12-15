"""
Motor de transcripción a codificación unaria para Máquina de Turing Universal (MTU).
Cumple estrictamente las reglas de codificación:
- Estados Q: unario (1, 11, 111...), con q0 siempre primero (= 1).
- Alfabeto de cinta Gamma: unario (1, 11, 111...), con blanco (□) siempre primero (= 1).
- Movimientos: L = 1, R = 11.
- Transiciones: D<qi>0<x>0<qj>0<y>0<Dir>
- Estados finales: F<qf1>0<qf2>... (si F = vacío, solo F seguido de blanco).
- Cinta completa: <w> + <Todas las reglas D...> + <F...>
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
import xml.etree.ElementTree as ET

from automata import Automata
from formatos import FormatosAutomata
from lenguajes import (
    prefijos,
    sufijos,
    subcadenas,
)
from eliminacion_lambda import eliminar_transiciones_lambda
from construccion_subconjuntos import construccion_subconjuntos
from eliminacion_inaccesibles import eliminar_estados_inaccesibles
from er_a_automata import er_a_pipeline_completo

try:
    from minimizacion import minimizar_afd
except ImportError:
    from minimizacion_afd import minimizar_afd


SIMBOLO_BLANCO_DEFAULT = "□"


class ErrorCodificacionMTU(ValueError):
    """Error controlado durante el análisis o transcripción hacia la MTU."""


@dataclass
class TransicionMT:
    origen: str
    lee: str
    destino: str
    escribe: str
    movimiento: str  # "L" o "R"


@dataclass
class EspecificacionMT:
    estados: List[str]
    alfabeto_cinta: List[str]
    estado_inicial: str
    estados_finales: List[str]
    transiciones: List[TransicionMT]
    simbolo_blanco: str = SIMBOLO_BLANCO_DEFAULT
    nombre: str = "Máquina de Turing"
    tipo_origen: str = "MT"
    notas: List[str] = field(default_factory=list)


@dataclass
class DetalleTransicionCodificada:
    descripcion_formal: str
    codigo_mtu: str
    componentes: Dict[str, str]


@dataclass
class ResultadoCodificacionMTU:
    cadena_mtu: str
    bloque_w: str
    bloque_transiciones: str
    bloque_finales: str
    mapa_estados: Dict[str, str]
    mapa_simbolos: Dict[str, str]
    mapa_movimientos: Dict[str, str]
    transiciones_codificadas: List[DetalleTransicionCodificada]
    especificacion: EspecificacionMT
    cadena_entrada_original: str


def _a_unario(indice_base_1: int) -> str:
    if indice_base_1 < 1:
        raise ErrorCodificacionMTU(f"Índice unario inválido: {indice_base_1}")
    return "1" * indice_base_1


def _normalizar_blanco(simbolo: Optional[str], simbolo_blanco: str = SIMBOLO_BLANCO_DEFAULT) -> str:
    if simbolo is None:
        return simbolo_blanco
    limpio = simbolo.strip()
    if limpio in ("", "□", "_", "B", "blank", "lambda", "λ", "ε"):
        return simbolo_blanco
    return limpio


def _tokenizar_cadena_w(
    cadena_w: str,
    simbolos_conocidos: Sequence[str],
    blanco: str,
) -> List[str]:
    texto = (cadena_w or "").strip()
    if texto in ("", "ε", "λ", "epsilon", "lambda"):
        return []

    if " " in texto:
        return [_normalizar_blanco(tok, blanco) for tok in texto.split() if tok.strip()]

    ordenados_longitud = sorted(
        [s for s in simbolos_conocidos if len(s) > 1],
        key=len,
        reverse=True,
    )
    if ordenados_longitud:
        tokens: List[str] = []
        i = 0
        while i < len(texto):
            emparejado = None
            for cand in ordenados_longitud:
                if texto.startswith(cand, i):
                    emparejado = cand
                    break
            if emparejado:
                tokens.append(emparejado)
                i += len(emparejado)
            else:
                tokens.append(_normalizar_blanco(texto[i], blanco))
                i += 1
        return tokens

    return [_normalizar_blanco(ch, blanco) for ch in texto]


def transcribir_a_mtu(
    especificacion: EspecificacionMT,
    cadena_w: str = "",
) -> ResultadoCodificacionMTU:
    """
    Transcribe una EspecificacionMT y una cadena de entrada w a la representación
    en cinta de la MTU según las reglas oficiales de codificación unaria.
    """
    if not especificacion.estados:
        raise ErrorCodificacionMTU("La máquina debe tener al menos un estado.")
    if especificacion.estado_inicial not in especificacion.estados:
        raise ErrorCodificacionMTU(
            f"El estado inicial '{especificacion.estado_inicial}' no pertenece a Q."
        )

    blanco = especificacion.simbolo_blanco or SIMBOLO_BLANCO_DEFAULT

    # 1. Ordenar Q colocando q0 obligatoriamente en primer lugar (= 1)
    estados_ordenados = [especificacion.estado_inicial] + [
        q for q in especificacion.estados if q != especificacion.estado_inicial
    ]
    mapa_estados: Dict[str, str] = {
        estado: _a_unario(idx) for idx, estado in enumerate(estados_ordenados, start=1)
    }

    # 2. Ordenar Gamma colocando el blanco (□) obligatoriamente en primer lugar (= 1)
    simbolos_extra = [s for s in especificacion.alfabeto_cinta if s != blanco]
    for t in especificacion.transiciones:
        for s in (t.lee, t.escribe):
            if s != blanco and s not in simbolos_extra:
                simbolos_extra.append(s)

    simbolos_w = _tokenizar_cadena_w(cadena_w, simbolos_extra, blanco)
    for s in simbolos_w:
        if s != blanco and s not in simbolos_extra:
            simbolos_extra.append(s)

    gamma_ordenado = [blanco] + simbolos_extra
    mapa_simbolos: Dict[str, str] = {
        simbolo: _a_unario(idx) for idx, simbolo in enumerate(gamma_ordenado, start=1)
    }

    # 3. Movimientos del cabezal: L = 1, R = 11
    mapa_movimientos = {"L": "1", "R": "11"}

    # 4. Codificar bloque <w>
    bloque_w = "0".join(mapa_simbolos[s] for s in simbolos_w) if simbolos_w else ""

    # 5. Codificar transiciones: D<qi>0<x>0<qj>0<y>0<Dir>
    detalles_transiciones: List[DetalleTransicionCodificada] = []
    codigos_reglas: List[str] = []

    for t in especificacion.transiciones:
        if t.origen not in mapa_estados:
            raise ErrorCodificacionMTU(f"Estado origen desconocido en transición: '{t.origen}'")
        if t.destino not in mapa_estados:
            raise ErrorCodificacionMTU(f"Estado destino desconocido en transición: '{t.destino}'")
        if t.lee not in mapa_simbolos:
            raise ErrorCodificacionMTU(f"Símbolo leído desconocido en transición: '{t.lee}'")
        if t.escribe not in mapa_simbolos:
            raise ErrorCodificacionMTU(f"Símbolo escrito desconocido en transición: '{t.escribe}'")

        mov = t.movimiento.upper().strip()
        if mov not in mapa_movimientos:
            raise ErrorCodificacionMTU(
                f"Movimiento '{t.movimiento}' no soportado por la codificación MTU (solo L o R)."
            )

        c_qi = mapa_estados[t.origen]
        c_x = mapa_simbolos[t.lee]
        c_qj = mapa_estados[t.destino]
        c_y = mapa_simbolos[t.escribe]
        c_dir = mapa_movimientos[mov]

        codigo_regla = f"D{c_qi}0{c_x}0{c_qj}0{c_y}0{c_dir}"
        codigos_reglas.append(codigo_regla)
        detalles_transiciones.append(
            DetalleTransicionCodificada(
                descripcion_formal=f"δ({t.origen}, {t.lee}) = ({t.destino}, {t.escribe}, {mov})",
                codigo_mtu=codigo_regla,
                componentes={
                    "qi": f"{t.origen} ({c_qi})",
                    "x": f"{t.lee} ({c_x})",
                    "qj": f"{t.destino} ({c_qj})",
                    "y": f"{t.escribe} ({c_y})",
                    "Dir": f"{mov} ({c_dir})",
                },
            )
        )

    bloque_transiciones = "".join(codigos_reglas)

    # 6. Codificar estados finales: F<qf1>0<qf2>... (si F = vacío, solo F seguido de blanco)
    finales_validos = [q for q in especificacion.estados_finales if q in mapa_estados]
    if not finales_validos:
        bloque_finales = "F "
    else:
        bloque_finales = "F" + "0".join(mapa_estados[q] for q in finales_validos)

    # 7. Cinta completa: <w> + <Todas las reglas D...> + <F...>
    cadena_mtu = f"{bloque_w}{bloque_transiciones}{bloque_finales}"

    return ResultadoCodificacionMTU(
        cadena_mtu=cadena_mtu,
        bloque_w=bloque_w,
        bloque_transiciones=bloque_transiciones,
        bloque_finales=bloque_finales,
        mapa_estados=mapa_estados,
        mapa_simbolos=mapa_simbolos,
        mapa_movimientos=mapa_movimientos,
        transiciones_codificadas=detalles_transiciones,
        especificacion=especificacion,
        cadena_entrada_original=cadena_w,
    )


# ==============================================================================
# 1. PARSERS DE ARCHIVOS JFLAP (.jff) Y OBJETOS `Automata` DE LA SUITE
# ==============================================================================


def cargar_jff_para_mtu(ruta_o_xml: str, nombre_archivo: Optional[str] = None) -> EspecificacionMT:
    """
    Carga un archivo .jff (ruta en disco o contenido XML en texto) de JFLAP.
    Soporta:
    - <type>turing</type> (Máquina de Turing de 1 cinta)
    - <type>fa</type> (Autómata Finito: si es AFND/AFND-λ, lo determiniza automáticamente)
    """
    ruta = Path(ruta_o_xml)
    if ruta.exists() and ruta.is_file():
        contenido_xml = ruta.read_text(encoding="utf-8", errors="replace")
        nombre = nombre_archivo or ruta.stem
    else:
        contenido_xml = ruta_o_xml
        nombre = nombre_archivo or "Archivo JFLAP"

    try:
        raiz = ET.fromstring(contenido_xml)
    except ET.ParseError as exc:
        raise ErrorCodificacionMTU(f"El archivo .jff no tiene un XML válido: {exc}") from exc

    tipo_nodo = raiz.find("type")
    tipo_jflap = (tipo_nodo.text or "").strip().lower() if tipo_nodo is not None else ""

    automaton_nodo = raiz.find("automaton")
    if automaton_nodo is None:
        raise ErrorCodificacionMTU("El archivo .jff no contiene la etiqueta <automaton>.")

    if tipo_jflap == "turing":
        return _parsear_jff_turing(automaton_nodo, nombre)

    if tipo_jflap == "fa":
        auto = FormatosAutomata.cargar_jff(contenido_xml)
        return desde_objeto_automata(
            auto,
            nombre=nombre,
            tipo_origen="Autómata Finito JFLAP (.jff) → MT equivalente",
        )

    raise ErrorCodificacionMTU(
        f"Tipo de estructura JFLAP no soportado para MTU: '{tipo_jflap or 'desconocido'}'. "
        "Usa un archivo de Máquina de Turing (<type>turing</type>) o Autómata Finito (<type>fa</type>)."
    )


def _extraer_estados_jff(automaton_nodo: ET.Element) -> Tuple[List[str], str, List[str]]:
    estados: List[str] = []
    estado_inicial: Optional[str] = None
    estados_finales: List[str] = []

    for state_el in automaton_nodo.findall("state"):
        sid = state_el.attrib.get("id", "")
        sname = (state_el.attrib.get("name") or f"q{sid}").strip()
        estados.append(sname)
        if state_el.find("initial") is not None:
            estado_inicial = sname
        if state_el.find("final") is not None:
            estados_finales.append(sname)

    if not estados:
        raise ErrorCodificacionMTU("El autómata JFLAP no define ningún estado.")
    if estado_inicial is None:
        estado_inicial = estados[0]

    return estados, estado_inicial, estados_finales


def _parsear_jff_turing(automaton_nodo: ET.Element, nombre: str) -> EspecificacionMT:
    if automaton_nodo.find("tapes") is not None:
        num_cintas = int((automaton_nodo.find("tapes").text or "1").strip())
        if num_cintas > 1:
            raise ErrorCodificacionMTU(
                f"El archivo .jff tiene {num_cintas} cintas. "
                "Las reglas de codificación MTU aplican a Máquinas de Turing de 1 cinta."
            )

    id_a_nombre: Dict[str, str] = {}
    for state_el in automaton_nodo.findall("state"):
        sid = state_el.attrib.get("id", "")
        id_a_nombre[sid] = (state_el.attrib.get("name") or f"q{sid}").strip()

    estados, estado_inicial, estados_finales = _extraer_estados_jff(automaton_nodo)
    blanco = SIMBOLO_BLANCO_DEFAULT
    simbolos_cinta: List[str] = []
    transiciones: List[TransicionMT] = []

    for trans_el in automaton_nodo.findall("transition"):
        from_id = (trans_el.findtext("from") or "").strip()
        to_id = (trans_el.findtext("to") or "").strip()
        if from_id not in id_a_nombre or to_id not in id_a_nombre:
            raise ErrorCodificacionMTU("Transición con referencia a estado inexistente en .jff.")

        lee = _normalizar_blanco(trans_el.findtext("read"), blanco)
        escribe = _normalizar_blanco(trans_el.findtext("write"), blanco)
        mov = (trans_el.findtext("move") or "").strip().upper()

        if mov == "S":
            raise ErrorCodificacionMTU(
                f"La transición δ({id_a_nombre[from_id]}, {lee}) usa movimiento 'S' (Stay). "
                "El esquema de codificación MTU solo admite movimientos L (1) y R (11)."
            )
        if mov not in ("L", "R"):
            raise ErrorCodificacionMTU(f"Movimiento inválido '{mov}' en transición JFLAP.")

        for s in (lee, escribe):
            if s != blanco and s not in simbolos_cinta:
                simbolos_cinta.append(s)

        transiciones.append(
            TransicionMT(
                origen=id_a_nombre[from_id],
                lee=lee,
                destino=id_a_nombre[to_id],
                escribe=escribe,
                movimiento=mov,
            )
        )

    return EspecificacionMT(
        estados=estados,
        alfabeto_cinta=[blanco] + simbolos_cinta,
        estado_inicial=estado_inicial,
        estados_finales=estados_finales,
        transiciones=transiciones,
        simbolo_blanco=blanco,
        nombre=nombre,
        tipo_origen="Máquina de Turing (.jff)",
    )


def desde_objeto_automata(
    automata_obj: Automata,
    nombre: str = "Autómata de la Suite",
    tipo_origen: str = "Autómata → MT equivalente",
    forzar_minimizacion: bool = True,
) -> EspecificacionMT:
    """
    Convierte cualquier instancia de `Automata` (src/automata.py) en una
    EspecificacionMT lista para codificar:
    - Si es AFND-λ o AFND, ejecuta eliminación λ -> subconjuntos -> inaccesibles.
    - Si `forzar_minimizacion=True`, minimiza el AFD resultante.
    - Transcribe cada δ(qi, a) = qj como δ(qi, a) = (qj, a, R).
    """
    if automata_obj is None:
        raise ErrorCodificacionMTU("No se proporcionó ningún autómata válido.")

    afd = _normalizar_a_afd(automata_obj, minimizar=forzar_minimizacion)

    if not afd.estados or not afd.estado_inicial:
        raise ErrorCodificacionMTU("El autómata no tiene estados o estado inicial definido.")

    estados_ordenados = [afd.estado_inicial] + sorted(
        [q for q in afd.estados if q != afd.estado_inicial]
    )
    estados_finales = [q for q in estados_ordenados if q in afd.estados_aceptacion]

    blanco = SIMBOLO_BLANCO_DEFAULT
    simbolos_cinta: List[str] = sorted([s for s in afd.alfabeto if s and s != blanco])
    transiciones: List[TransicionMT] = []

    trans_ordenadas = sorted(
        afd.transiciones,
        key=lambda t: (0 if t.origen == afd.estado_inicial else 1, t.origen, t.simbolo, t.destino),
    )

    for t in trans_ordenadas:
        if not t.simbolo:
            raise ErrorCodificacionMTU("Quedó una transición λ sin eliminar antes de transcribir.")
        if t.simbolo != blanco and t.simbolo not in simbolos_cinta:
            simbolos_cinta.append(t.simbolo)
        transiciones.append(
            TransicionMT(
                origen=t.origen,
                lee=t.simbolo,
                destino=t.destino,
                escribe=t.simbolo,
                movimiento="R",
            )
        )

    return EspecificacionMT(
        estados=estados_ordenados,
        alfabeto_cinta=[blanco] + simbolos_cinta,
        estado_inicial=afd.estado_inicial,
        estados_finales=estados_finales,
        transiciones=transiciones,
        simbolo_blanco=blanco,
        nombre=nombre,
        tipo_origen=tipo_origen,
        notas=[
            f"Autómata normalizado a {afd.tipo} ({len(estados_ordenados)} estados) y transcrito con δ(qi, a) = (qj, a, R)."
        ],
    )


def _normalizar_a_afd(auto: Automata, minimizar: bool = True) -> Automata:
    actual = auto
    tiene_lambda = any(t.es_lambda() for t in actual.transiciones)
    if tiene_lambda:
        actual = eliminar_transiciones_lambda(actual)

    # Verificar si hay no determinismo
    tabla = actual.obtener_tabla_transiciones()
    es_no_det = any(
        len(dests) > 1
        for trans_por_simb in tabla.values()
        for dests in trans_por_simb.values()
    )

    if es_no_det or actual.tipo != "AFD":
        actual = construccion_subconjuntos(actual)

    actual = eliminar_estados_inaccesibles(actual)

    if minimizar and len(actual.estados) > 1:
        try:
            actual = minimizar_afd(actual)
        except Exception:
            pass

    return actual


# ==============================================================================
# 2. EXPRESIONES REGULARES -> MTU (VÍA `er_a_automata.py`)
# ==============================================================================


def desde_expresion_regular(expresion: str) -> EspecificacionMT:
    """
    Compila una Expresión Regular con el pipeline oficial de Práctica 4
    (Thompson -> Eliminación λ -> Subconjuntos -> Minimización) y la transcribe a MTU.
    """
    er_limpia = (expresion or "").strip()
    if not er_limpia:
        raise ErrorCodificacionMTU("Ingresa una expresión regular antes de transcribir.")

    try:
        resultado_pipeline = er_a_pipeline_completo(er_limpia, renombrar_afd=True)
        afd_minimo = resultado_pipeline["afd_minimo"]
    except Exception as exc:
        raise ErrorCodificacionMTU(f"Error al compilar la expresión regular '{er_limpia}': {exc}") from exc

    return desde_objeto_automata(
        afd_minimo,
        nombre=f"ER: {er_limpia}",
        tipo_origen="Expresión Regular → AFD mínimo → MT",
        forzar_minimizacion=False,
    )


# ==============================================================================
# 3. LENGUAJES Y OPERACIONES DE PRÁCTICA 1 -> AFD MÍNIMO -> MTU
# ==============================================================================


def _construir_afd_desde_lenguaje_finito(palabras: Sequence[str], nombre_lenguaje: str) -> Automata:
    """
    Construye un árbol de prefijos (Trie) determinista que reconoce exactamente
    el conjunto finito de palabras `palabras` y lo minimiza a AFD óptimo.
    """
    limpias = []
    for p in palabras:
        tok = p.strip()
        if tok in ("ε", "λ", "epsilon", "lambda"):
            limpias.append("")
        else:
            limpias.append(tok)

    palabras_unicas = sorted(set(limpias), key=lambda s: (len(s), s))
    if not palabras_unicas:
        raise ErrorCodificacionMTU("El lenguaje finito está vacío; ingresa al menos una cadena (o ε).")

    alfabeto = sorted({ch for w in palabras_unicas for ch in w})
    auto = Automata(alfabeto=set(alfabeto), estado_inicial="q0")
    auto.agregar_estado("q0", es_inicial=True, es_final=("" in palabras_unicas))

    siguiente_id = 1
    transiciones_trie: Dict[Tuple[str, str], str] = {}

    for palabra in palabras_unicas:
        estado_actual = "q0"
        for ch in palabra:
            clave = (estado_actual, ch)
            if clave not in transiciones_trie:
                nuevo_estado = f"q{siguiente_id}"
                siguiente_id += 1
                auto.agregar_estado(nuevo_estado, es_inicial=False, es_final=False)
                auto.agregar_transicion(estado_actual, ch, nuevo_estado)
                transiciones_trie[clave] = nuevo_estado
            estado_actual = transiciones_trie[clave]
        auto.estados_aceptacion.add(estado_actual)
        auto.metadatos_estados[estado_actual].es_final = True

    auto._actualizar_tipo()
    if len(auto.estados) > 1:
        try:
            auto = minimizar_afd(auto)
        except Exception:
            pass
    return auto


def desde_lenguaje_o_operacion_p1(
    operacion: str,
    entrada: str,
) -> Tuple[EspecificacionMT, List[str]]:
    """
    Permite colocar directamente un lenguaje finito o una operación de la Práctica 1
    y genera su AFD mínimo + transcripción para la MTU:
    - 'lenguaje_finito': L = {w1, w2, ...} (separadas por coma)
    - 'prefijos': Prefijos(s)
    - 'sufijos': Sufijos(s)
    - 'subcadenas': Subcadenas(s)
    - 'kleene': Σ* sobre el alfabeto Σ (ej: '0, 1')
    - 'positiva': Σ+ sobre el alfabeto Σ (ej: '0, 1')
    """
    texto = (entrada or "").strip()
    if not texto:
        raise ErrorCodificacionMTU("Ingresa el lenguaje, cadena o alfabeto requerido.")

    if operacion == "lenguaje_finito":
        palabras = [x.strip() for x in texto.split(",") if x.strip()]
        afd = _construir_afd_desde_lenguaje_finito(palabras, f"L = {{{', '.join(palabras)}}}")
        spec = desde_objeto_automata(
            afd,
            nombre=f"Lenguaje finito L = {{{', '.join(palabras)}}}",
            tipo_origen="Lenguaje Finito → AFD mínimo → MT",
            forzar_minimizacion=False,
        )
        return spec, palabras

    if operacion == "prefijos":
        res = list(prefijos(texto))
        afd = _construir_afd_desde_lenguaje_finito(res, f"Prefijos({texto})")
        spec = desde_objeto_automata(
            afd,
            nombre=f"Prefijos('{texto}')",
            tipo_origen="Práctica 1 (Prefijos) → AFD mínimo → MT",
            forzar_minimizacion=False,
        )
        return spec, res

    if operacion == "sufijos":
        res = list(sufijos(texto))
        afd = _construir_afd_desde_lenguaje_finito(res, f"Sufijos({texto})")
        spec = desde_objeto_automata(
            afd,
            nombre=f"Sufijos('{texto}')",
            tipo_origen="Práctica 1 (Sufijos) → AFD mínimo → MT",
            forzar_minimizacion=False,
        )
        return spec, res

    if operacion == "subcadenas":
        res = list(subcadenas(texto))
        afd = _construir_afd_desde_lenguaje_finito(res, f"Subcadenas({texto})")
        spec = desde_objeto_automata(
            afd,
            nombre=f"Subcadenas('{texto}')",
            tipo_origen="Práctica 1 (Subcadenas) → AFD mínimo → MT",
            forzar_minimizacion=False,
        )
        return spec, res

    if operacion in ("kleene", "positiva"):
        alfabeto = sorted({x.strip() for x in texto.split(",") if x.strip()})
        if not alfabeto:
            raise ErrorCodificacionMTU("Ingresa al menos un símbolo para Σ (ej: 0, 1).")

        afd = Automata(alfabeto=set(alfabeto), estado_inicial="q0")
        if operacion == "kleene":
            # Σ*: 1 solo estado inicial y de aceptación con lazo para todo a ∈ Σ
            afd.agregar_estado("q0", es_inicial=True, es_final=True)
            for simb in alfabeto:
                afd.agregar_transicion("q0", simb, "q0")
            etq = f"Σ* con Σ={{{', '.join(alfabeto)}}}"
        else:
            # Σ+: q0 (no final) -> q1 (final) con lazo en q1 para todo a ∈ Σ
            afd.agregar_estado("q0", es_inicial=True, es_final=False)
            afd.agregar_estado("q1", es_inicial=False, es_final=True)
            for simb in alfabeto:
                afd.agregar_transicion("q0", simb, "q1")
                afd.agregar_transicion("q1", simb, "q1")
            etq = f"Σ+ con Σ={{{', '.join(alfabeto)}}}"

        afd._actualizar_tipo()
        spec = desde_objeto_automata(
            afd,
            nombre=etq,
            tipo_origen=f"Práctica 1 ({'Cerradura de Kleene' if operacion == 'kleene' else 'Cerradura Positiva'}) → MT",
            forzar_minimizacion=False,
        )
        return spec, [etq]

    raise ErrorCodificacionMTU(f"Operación de lenguaje no reconocida: '{operacion}'.")


def ejemplo_oficial_pdf() -> Tuple[EspecificacionMT, str]:
    """
    Ejemplo exacto de `Reglas de codificación.pdf`:
    - Q = {q5, q2}, q0 = q5
    - Gamma = {□, a, b}
    - F = {q2}
    - Cadena esperada para w = 'ab': 110111D1011010111011D1011101011101D10101101011F11
    """
    spec = EspecificacionMT(
        estados=["q5", "q2"],
        alfabeto_cinta=["□", "a", "b"],
        estado_inicial="q5",
        estados_finales=["q2"],
        transiciones=[
            TransicionMT("q5", "a", "q5", "b", "R"),
            TransicionMT("q5", "b", "q5", "b", "L"),
            TransicionMT("q5", "□", "q2", "□", "R"),
        ],
        simbolo_blanco="□",
        nombre="Ejemplo Oficial PDF (Sustituye 'a' por 'b')",
        tipo_origen="Ejemplo de Referencia (PDF)",
        notas=[
            "Ejemplo exacto de Reglas de codificación.pdf con w = ab.",
            "Resultado esperado: 110111D1011010111011D1011101011101D10101101011F11",
        ],
    )
    return spec, "ab"