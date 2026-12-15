"""
Motor de simulación para Autómatas de Pila (APD y APND)
con soporte para aceptación por estado final o pila vacía,
y compatibilidad con JFLAP (.jff <type>pda</type>).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math
from typing import Dict, List, Optional, Set, Tuple
import xml.etree.ElementTree as ET
from xml.dom import minidom


@dataclass(frozen=True)
class TransicionAP:
    origen: str
    entrada: str     # símbolo de entrada o 'λ' (cadena vacía)
    desapila: str    # símbolo tope de pila a consumir o 'λ'
    destino: str
    apila: str       # cadena a apilar (primer carácter = nuevo tope) o 'λ'


@dataclass
class EspecificacionAP:
    nombre: str
    estados: List[str]
    alfabeto_entrada: List[str]
    alfabeto_pila: List[str]
    estado_inicial: str
    simbolo_inicial_pila: str
    estados_finales: List[str]
    transiciones: List[TransicionAP]
    modo_aceptacion: str = "final"  # "final" | "pila_vacia" | "ambos"


@dataclass
class ConfiguracionAP:
    estado: str
    indice_entrada: int
    pila: Tuple[str, ...]  # tope en índice 0
    regla_usada: str = "Configuración inicial"


def _normalizar_lambda(simb: str) -> str:
    s = (simb or "").strip()
    if s in ("", "λ", "ε", "lambda", "eps", "epsilon"):
        return "λ"
    return s


def parsear_ap_texto(texto: str, nombre: str = "Autómata de Pila") -> EspecificacionAP:
    """
    Formato de texto para Autómatas de Pila:
      estados: q0, q1, qf
      inicial: q0
      finales: qf
      pila_inicial: Z
      aceptacion: final
      transiciones:
      q0, a, Z -> q0, AZ
      q0, a, A -> q0, AA
      q0, b, A -> q1, λ
      q1, b, A -> q1, λ
      q1, λ, Z -> qf, Z
    """
    lineas = [ln.strip() for ln in (texto or "").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lineas:
        raise ValueError("La definición del Autómata de Pila está vacía.")

    estados: List[str] = []
    estado_inicial: Optional[str] = None
    estados_finales: List[str] = []
    simbolo_pila_ini = "Z"
    modo_aceptacion = "final"
    transiciones: List[TransicionAP] = []
    alfabeto_ent: Set[str] = set()
    alfabeto_pila: Set[str] = {"Z"}
    en_trans = False

    for ln in lineas:
        low = ln.lower()
        if low.startswith("estados:"):
            estados = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("inicial:"):
            estado_inicial = ln.split(":", 1)[1].strip()
        elif low.startswith("finales:"):
            estados_finales = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("pila_inicial:"):
            simbolo_pila_ini = ln.split(":", 1)[1].strip() or "Z"
            alfabeto_pila.add(simbolo_pila_ini)
        elif low.startswith("aceptacion:"):
            val = ln.split(":", 1)[1].strip().lower()
            if val in ("final", "pila_vacia", "ambos"):
                modo_aceptacion = val
        elif low.startswith("transiciones:"):
            en_trans = True
        elif en_trans or "->" in ln:
            if "->" not in ln:
                raise ValueError(f"Falta '->' en la transición: {ln}")
            izq, der = ln.split("->", 1)
            partes_izq = [p.strip() for p in izq.split(",")]
            partes_der = [p.strip() for p in der.split(",")]
            if len(partes_izq) != 3 or len(partes_der) != 2:
                raise ValueError(
                    f"Sintaxis esperada: 'q_origen, entrada, desapila -> q_destino, apila'. Recibido: {ln}"
                )
            q_orig, ent, pop_s = partes_izq[0], _normalizar_lambda(partes_izq[1]), _normalizar_lambda(partes_izq[2])
            q_dest, push_s = partes_der[0], _normalizar_lambda(partes_der[1])

            for q in (q_orig, q_dest):
                if q not in estados:
                    estados.append(q)
            if ent != "λ":
                alfabeto_ent.add(ent)
            if pop_s != "λ":
                alfabeto_pila.add(pop_s)
            if push_s != "λ":
                for ch in push_s:
                    alfabeto_pila.add(ch)

            transiciones.append(
                TransicionAP(
                    origen=q_orig,
                    entrada=ent,
                    desapila=pop_s,
                    destino=q_dest,
                    apila=push_s,
                )
            )

    if not estados:
        raise ValueError("Debes declarar al menos un estado.")
    if not estado_inicial:
        estado_inicial = estados[0]
    if not transiciones:
        raise ValueError("Debes definir al menos una transición.")

    return EspecificacionAP(
        nombre=nombre,
        estados=estados,
        alfabeto_entrada=sorted(alfabeto_ent),
        alfabeto_pila=sorted(alfabeto_pila),
        estado_inicial=estado_inicial,
        simbolo_inicial_pila=simbolo_pila_ini,
        estados_finales=estados_finales,
        transiciones=transiciones,
        modo_aceptacion=modo_aceptacion,
    )


def _es_configuracion_aceptada(spec: EspecificacionAP, cfg: ConfiguracionAP, longitud_cadena: int) -> bool:
    if cfg.indice_entrada != longitud_cadena:
        return False
    por_final = cfg.estado in spec.estados_finales
    por_pila = len(cfg.pila) == 0
    if spec.modo_aceptacion == "pila_vacia":
        return por_pila
    if spec.modo_aceptacion == "ambos":
        return por_final or por_pila
    return por_final


def simular_ap(spec: EspecificacionAP, cadena: str, max_exploraciones: int = 4000) -> dict:
    """
    Simula un Autómata de Pila (determinista o no determinista) por búsqueda en anchura (BFS)
    y devuelve la traza paso a paso de la rama ganadora (o la rama más profunda explorada).
    """
    w = cadena or ""
    n = len(w)
    cfg_inicial = ConfiguracionAP(
        estado=spec.estado_inicial,
        indice_entrada=0,
        pila=(spec.simbolo_inicial_pila,),
        regla_usada="Inicio",
    )

    cola = deque([(cfg_inicial, [cfg_inicial])])
    visitados: Set[Tuple[str, int, Tuple[str, ...]]] = {
        (cfg_inicial.estado, cfg_inicial.indice_entrada, cfg_inicial.pila)
    }
    mejor_camino: List[ConfiguracionAP] = [cfg_inicial]
    explorados = 0

    while cola and explorados < max_exploraciones:
        actual, camino = cola.popleft()
        explorados += 1

        if len(camino) > len(mejor_camino):
            mejor_camino = camino

        if _es_configuracion_aceptada(spec, actual, n):
            return {
                "aceptada": True,
                "camino": camino,
                "explorados": explorados,
                "mensaje": f"ACEPTADA en {len(camino) - 1} transición(es) (estado '{actual.estado}', pila={list(actual.pila) or ['ε']}).",
            }

        simbolo_actual = w[actual.indice_entrada] if actual.indice_entrada < n else None
        tope_pila = actual.pila[0] if actual.pila else None

        for t in spec.transiciones:
            if t.origen != actual.estado:
                continue

            # Verificar lectura de entrada
            if t.entrada == "λ":
                sig_idx = actual.indice_entrada
            elif simbolo_actual is not None and t.entrada == simbolo_actual:
                sig_idx = actual.indice_entrada + 1
            else:
                continue

            # Verificar desapilado
            if t.desapila == "λ":
                pila_restante = actual.pila
            elif tope_pila is not None and t.desapila == tope_pila:
                pila_restante = actual.pila[1:]
            else:
                continue

            # Aplicar apilado (el primer carácter de t.apila queda en el tope)
            if t.apila == "λ":
                nueva_pila = pila_restante
            else:
                nueva_pila = tuple(t.apila) + pila_restante

            if len(nueva_pila) > 120:
                continue

            clave = (t.destino, sig_idx, nueva_pila)
            if clave not in visitados:
                visitados.add(clave)
                sig_cfg = ConfiguracionAP(
                    estado=t.destino,
                    indice_entrada=sig_idx,
                    pila=nueva_pila,
                    regla_usada=f"δ({t.origen}, {t.entrada}, {t.desapila}) → ({t.destino}, {t.apila})",
                )
                cola.append((sig_cfg, camino + [sig_cfg]))

    ultimo = mejor_camino[-1]
    return {
        "aceptada": False,
        "camino": mejor_camino,
        "explorados": explorados,
        "mensaje": f"RECHAZADA tras explorar {explorados} configuración(es) (último estado: '{ultimo.estado}').",
    }


def importar_ap_jflap(contenido_xml: str, nombre: str = "AP_JFLAP") -> EspecificacionAP:
    """Importa un archivo .jff de JFLAP de tipo Autómata de Pila (<type>pda</type>)."""
    root = ET.fromstring((contenido_xml or "").strip())
    tipo = (root.findtext("type") or "").strip().lower()
    if tipo and tipo != "pda":
        raise ValueError(f"El archivo .jff es de tipo '{tipo}', no un Autómata de Pila ('pda').")

    automaton = root.find("automaton") or root
    id_a_nombre: Dict[str, str] = {}
    estados: List[str] = []
    inicial: Optional[str] = None
    finales: List[str] = []

    for st in automaton.findall("state"):
        sid = st.attrib.get("id", "").strip()
        sname = (st.attrib.get("name") or f"q{sid}").strip()
        id_a_nombre[sid] = sname
        estados.append(sname)
        if st.find("initial") is not None:
            inicial = sname
        if st.find("final") is not None:
            finales.append(sname)

    if not estados:
        raise ValueError("El archivo .jff no contiene estados.")
    if inicial is None:
        inicial = estados[0]

    transiciones: List[TransicionAP] = []
    alf_ent: Set[str] = set()
    alf_pila: Set[str] = {"Z"}

    for tr in automaton.findall("transition"):
        f_id = (tr.findtext("from") or "").strip()
        t_id = (tr.findtext("to") or "").strip()
        if f_id not in id_a_nombre or t_id not in id_a_nombre:
            continue
        ent = _normalizar_lambda(tr.findtext("read") or "")
        pop_s = _normalizar_lambda(tr.findtext("pop") or "")
        push_s = _normalizar_lambda(tr.findtext("push") or "")
        if ent != "λ":
            alf_ent.add(ent)
        if pop_s != "λ":
            alf_pila.add(pop_s)
        if push_s != "λ":
            for ch in push_s:
                alf_pila.add(ch)
        transiciones.append(
            TransicionAP(
                origen=id_a_nombre[f_id],
                entrada=ent,
                desapila=pop_s,
                destino=id_a_nombre[t_id],
                apila=push_s,
            )
        )

    return EspecificacionAP(
        nombre=nombre,
        estados=estados,
        alfabeto_entrada=sorted(alf_ent),
        alfabeto_pila=sorted(alf_pila),
        estado_inicial=inicial,
        simbolo_inicial_pila="Z",
        estados_finales=finales,
        transiciones=transiciones,
        modo_aceptacion="final" if finales else "pila_vacia",
    )


def exportar_ap_jflap(spec: EspecificacionAP) -> str:
    """Exporta un EspecificacionAP a XML compatible con JFLAP (<type>pda</type>)."""
    structure = ET.Element("structure")
    ET.SubElement(structure, "type").text = "pda"
    automaton = ET.SubElement(structure, "automaton")

    nombre_a_id: Dict[str, str] = {}
    n = max(len(spec.estados), 1)
    for idx, q in enumerate(spec.estados):
        sid = str(idx)
        nombre_a_id[q] = sid
        ang = (2 * math.pi * idx / n) - math.pi
        st_el = ET.SubElement(automaton, "state", id=sid, name=q)
        ET.SubElement(st_el, "x").text = str(round(260.0 + 130.0 * math.cos(ang), 1))
        ET.SubElement(st_el, "y").text = str(round(200.0 + 130.0 * math.sin(ang), 1))
        if q == spec.estado_inicial:
            ET.SubElement(st_el, "initial")
        if q in spec.estados_finales:
            ET.SubElement(st_el, "final")

    for t in spec.transiciones:
        if t.origen not in nombre_a_id or t.destino not in nombre_a_id:
            continue
        tr_el = ET.SubElement(automaton, "transition")
        ET.SubElement(tr_el, "from").text = nombre_a_id[t.origen]
        ET.SubElement(tr_el, "to").text = nombre_a_id[t.destino]
        r_el = ET.SubElement(tr_el, "read")
        if t.entrada != "λ":
            r_el.text = t.entrada
        pop_el = ET.SubElement(tr_el, "pop")
        if t.desapila != "λ":
            pop_el.text = t.desapila
        push_el = ET.SubElement(tr_el, "push")
        if t.apila != "λ":
            push_el.text = t.apila

    raw = ET.tostring(structure, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def ejemplo_ap_anbn() -> Tuple[EspecificacionAP, str]:
    texto = """
estados: q0, q1, qf
inicial: q0
finales: qf
pila_inicial: Z
aceptacion: final
transiciones:
q0, a, Z -> q0, AZ
q0, a, A -> q0, AA
q0, b, A -> q1, λ
q1, b, A -> q1, λ
q1, λ, Z -> qf, Z
"""
    return parsear_ap_texto(texto, nombre="Ejemplo APD: L = { a^n b^n | n >= 1 }"), "aaabbb"