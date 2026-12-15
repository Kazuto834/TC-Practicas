"""
Importación y exportación de Máquinas de Turing en formato JFLAP (.jff)
con soporte para 1 cinta y multicinta (<tapes>k</tapes>).
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import Dict, List, Optional

from codificacion_mtu import ErrorCodificacionMTU, EspecificacionMT, TransicionMT
from motor_mt import (
    EspecificacionMTMulticinta,
    TransicionMulticinta,
    reducir_multicinta_a_1cinta,
)


def _obtener_movimiento_1c(t: object) -> str:
    for attr in ("movimiento", "dir", "direccion", "desplazamiento"):
        val = getattr(t, attr, None)
        if val is not None:
            return str(val).upper()
    return "R"


def importar_mt_multicinta_jflap(contenido_xml: str, nombre_archivo: str = "MT_JFLAP") -> EspecificacionMTMulticinta:
    """
    Importa cualquier archivo .jff de Máquina de Turing (1 cinta o multicinta con <tapes>k</tapes>).
    """
    xml_limpio = (contenido_xml or "").strip()
    if not xml_limpio:
        raise ErrorCodificacionMTU("El archivo .jff está vacío.")

    try:
        root = ET.fromstring(xml_limpio)
    except ET.ParseError as exc:
        raise ErrorCodificacionMTU(f"XML inválido en el archivo .jff: {exc}") from exc

    tipo = (root.findtext("type") or "").strip().lower()
    if tipo and tipo != "turing":
        raise ErrorCodificacionMTU(
            f"El archivo es de tipo '{tipo}', no una Máquina de Turing ('turing')."
        )

    tapes_txt = (root.findtext("tapes") or "").strip()
    num_cintas = int(tapes_txt) if tapes_txt.isdigit() and int(tapes_txt) >= 1 else 1

    automaton = root.find("automaton")
    if automaton is None:
        automaton = root

    id_a_nombre: Dict[str, str] = {}
    estados: List[str] = []
    estado_inicial: Optional[str] = None
    estados_finales: List[str] = []

    for st in automaton.findall("state"):
        st_id = st.attrib.get("id", "").strip()
        st_name = (st.attrib.get("name") or f"q{st_id}").strip()
        if not st_id:
            continue
        id_a_nombre[st_id] = st_name
        estados.append(st_name)
        if st.find("initial") is not None:
            estado_inicial = st_name
        if st.find("final") is not None:
            estados_finales.append(st_name)

    if not estados:
        raise ErrorCodificacionMTU("El archivo .jff no contiene estados (<state>).")
    if estado_inicial is None:
        estado_inicial = estados[0]

    estados_ordenados = [estado_inicial] + [q for q in estados if q != estado_inicial]
    blanco = "□"
    alfabeto_cinta: List[str] = [blanco]
    transiciones: List[TransicionMulticinta] = []

    for tr in automaton.findall("transition"):
        from_id = (tr.findtext("from") or "").strip()
        to_id = (tr.findtext("to") or "").strip()
        if from_id not in id_a_nombre or to_id not in id_a_nombre:
            continue

        lee_cintas = [blanco] * num_cintas
        esc_cintas = [blanco] * num_cintas
        mov_cintas = ["R"] * num_cintas

        for r_el in tr.findall("read"):
            tape_idx = int(r_el.attrib.get("tape", "1")) - 1
            if 0 <= tape_idx < num_cintas:
                lee_cintas[tape_idx] = (r_el.text or "").strip() or blanco

        for w_el in tr.findall("write"):
            tape_idx = int(w_el.attrib.get("tape", "1")) - 1
            if 0 <= tape_idx < num_cintas:
                esc_cintas[tape_idx] = (w_el.text or "").strip() or blanco

        for m_el in tr.findall("move"):
            tape_idx = int(m_el.attrib.get("tape", "1")) - 1
            if 0 <= tape_idx < num_cintas:
                mov_val = (m_el.text or "R").strip().upper()
                if mov_val not in ("L", "R", "S"):
                    raise ErrorCodificacionMTU(f"Movimiento JFLAP no válido: '{mov_val}'.")
                mov_cintas[tape_idx] = mov_val

        for simb in lee_cintas + esc_cintas:
            if simb not in alfabeto_cinta:
                alfabeto_cinta.append(simb)

        transiciones.append(
            TransicionMulticinta(
                origen=id_a_nombre[from_id],
                lee=tuple(lee_cintas),
                destino=id_a_nombre[to_id],
                escribe=tuple(esc_cintas),
                mueve=tuple(mov_cintas),
            )
        )

    if not transiciones:
        raise ErrorCodificacionMTU("La Máquina de Turing en .jff no contiene transiciones.")

    return EspecificacionMTMulticinta(
        nombre=nombre_archivo,
        num_cintas=num_cintas,
        estados=estados_ordenados,
        alfabeto_cinta=alfabeto_cinta,
        simbolo_blanco=blanco,
        estado_inicial=estado_inicial,
        estados_finales=estados_finales,
        transiciones=transiciones,
    )


def importar_mt_jflap(contenido_xml: str, nombre_archivo: str = "MT_JFLAP") -> EspecificacionMT:
    """
    Lee un .jff de MT (1 cinta o multicinta) y lo entrega como EspecificacionMT de 1 cinta
    (aplicando reducción automática si tiene 2 o más cintas) listo para la MTU.
    """
    spec_multi = importar_mt_multicinta_jflap(contenido_xml, nombre_archivo=nombre_archivo)
    return reducir_multicinta_a_1cinta(spec_multi)


def exportar_mt_jflap(spec: EspecificacionMT) -> str:
    """Exporta una EspecificacionMT de 1 cinta a JFLAP (.jff)."""
    structure = ET.Element("structure")
    ET.SubElement(structure, "type").text = "turing"
    automaton = ET.SubElement(structure, "automaton")

    nombre_a_id: Dict[str, str] = {}
    estados = list(spec.estados)
    n = max(len(estados), 1)

    for idx, q in enumerate(estados):
        st_id = str(idx)
        nombre_a_id[q] = st_id
        ang = (2 * math.pi * idx / n) - math.pi
        st_el = ET.SubElement(automaton, "state", id=st_id, name=q)
        ET.SubElement(st_el, "x").text = str(round(260.0 + 130.0 * math.cos(ang), 1))
        ET.SubElement(st_el, "y").text = str(round(200.0 + 130.0 * math.sin(ang), 1))
        if q == spec.estado_inicial:
            ET.SubElement(st_el, "initial")
        if q in spec.estados_finales:
            ET.SubElement(st_el, "final")

    blanco = spec.simbolo_blanco or "□"
    for t in spec.transiciones:
        if t.origen not in nombre_a_id or t.destino not in nombre_a_id:
            continue
        tr_el = ET.SubElement(automaton, "transition")
        ET.SubElement(tr_el, "from").text = nombre_a_id[t.origen]
        ET.SubElement(tr_el, "to").text = nombre_a_id[t.destino]
        r_el = ET.SubElement(tr_el, "read")
        if t.lee not in (blanco, "□", "B", ""):
            r_el.text = t.lee
        w_el = ET.SubElement(tr_el, "write")
        if t.escribe not in (blanco, "□", "B", ""):
            w_el.text = t.escribe
        ET.SubElement(tr_el, "move").text = _obtener_movimiento_1c(t) or "R"

    raw_xml = ET.tostring(structure, encoding="utf-8")
    return minidom.parseString(raw_xml).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def exportar_mt_multicinta_jflap(spec: EspecificacionMTMulticinta) -> str:
    """Exporta una EspecificacionMTMulticinta (1, 2 o k cintas) a JFLAP (.jff)."""
    structure = ET.Element("structure")
    ET.SubElement(structure, "type").text = "turing"
    if spec.num_cintas > 1:
        ET.SubElement(structure, "tapes").text = str(spec.num_cintas)

    automaton = ET.SubElement(structure, "automaton")
    nombre_a_id: Dict[str, str] = {}
    estados = list(spec.estados)
    n = max(len(estados), 1)

    for idx, q in enumerate(estados):
        st_id = str(idx)
        nombre_a_id[q] = st_id
        ang = (2 * math.pi * idx / n) - math.pi
        st_el = ET.SubElement(automaton, "state", id=st_id, name=q)
        ET.SubElement(st_el, "x").text = str(round(260.0 + 130.0 * math.cos(ang), 1))
        ET.SubElement(st_el, "y").text = str(round(200.0 + 130.0 * math.sin(ang), 1))
        if q == spec.estado_inicial:
            ET.SubElement(st_el, "initial")
        if q in spec.estados_finales:
            ET.SubElement(st_el, "final")

    blanco = spec.simbolo_blanco or "□"
    for t in spec.transiciones:
        if t.origen not in nombre_a_id or t.destino not in nombre_a_id:
            continue
        tr_el = ET.SubElement(automaton, "transition")
        ET.SubElement(tr_el, "from").text = nombre_a_id[t.origen]
        ET.SubElement(tr_el, "to").text = nombre_a_id[t.destino]

        for i in range(spec.num_cintas):
            attrs = {"tape": str(i + 1)} if spec.num_cintas > 1 else {}
            r_el = ET.SubElement(tr_el, "read", **attrs)
            if t.lee[i] not in (blanco, "□", "B", ""):
                r_el.text = t.lee[i]

            w_el = ET.SubElement(tr_el, "write", **attrs)
            if t.escribe[i] not in (blanco, "□", "B", ""):
                w_el.text = t.escribe[i]

            m_el = ET.SubElement(tr_el, "move", **attrs)
            m_el.text = t.mueve[i] or "R"

    raw_xml = ET.tostring(structure, encoding="utf-8")
    return minidom.parseString(raw_xml).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")