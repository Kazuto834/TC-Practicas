"""
Vista de la Práctica 9: Codificador y Simulador de Máquina de Turing Universal (MTU).
Compatible con flet[web]==0.86.5.
"""

from __future__ import annotations

import json
import math
import os
from typing import Callable, Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
from xml.dom import minidom
import flet as ft
import flet.canvas as cv

from codificacion_mtu import (
    ErrorCodificacionMTU,
    EspecificacionMT,
    TransicionMT,
    transcribir_a_mtu,
)


def _crear_transicion_mt(origen: str, lee: str, destino: str, escribe: str, mov: str) -> TransicionMT:
    campos = getattr(TransicionMT, "__dataclass_fields__", {})
    kwargs = {"origen": origen, "lee": lee, "destino": destino, "escribe": escribe}
    for candidato in ("direccion", "movimiento", "dir", "desplazamiento"):
        if candidato in campos:
            kwargs[candidato] = mov
            break
    return TransicionMT(**kwargs)


def _obtener_movimiento(t: TransicionMT) -> str:
    for attr in ("direccion", "movimiento", "dir", "desplazamiento"):
        if hasattr(t, attr):
            return str(getattr(t, attr))
    return "R"


def _ejemplo_mt_sustitucion() -> Tuple[EspecificacionMT, str]:
    trans = [
        _crear_transicion_mt("q5", "a", "q5", "b", "R"),
        _crear_transicion_mt("q5", "b", "q5", "b", "L"),
        _crear_transicion_mt("q5", "□", "q2", "□", "R"),
    ]
    spec = EspecificacionMT(
        nombre="Ejemplo (Sustituye 'a' por 'b')",
        tipo_origen="MT 1 Cinta",
        estados=["q5", "q2"],
        alfabeto_cinta=["□", "a", "b"],
        simbolo_blanco="□",
        estado_inicial="q5",
        estados_finales=["q2"],
        transiciones=trans,
    )
    return spec, "ab"


def _parsear_mt_manual_o_archivo(contenido: str, nombre: str = "MT Cargada") -> EspecificacionMT:
    txt = (contenido or "").strip()
    if not txt:
        raise ErrorCodificacionMTU("El contenido de la Máquina de Turing está vacío.")

    blanco = "□"

    if txt.startswith("<"):
        root = ET.fromstring(txt)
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
            raise ErrorCodificacionMTU("El archivo XML/JFLAP no contiene estados.")
        if inicial is None:
            inicial = estados[0]

        alfabeto: List[str] = [blanco]
        transiciones: List[TransicionMT] = []
        for tr in automaton.findall("transition"):
            f_id = (tr.findtext("from") or "").strip()
            t_id = (tr.findtext("to") or "").strip()
            if f_id not in id_a_nombre or t_id not in id_a_nombre:
                continue
            lee = (tr.findtext("read") or "").strip() or blanco
            esc = (tr.findtext("write") or "").strip() or blanco
            mov = ((tr.findtext("move") or "R").strip() or "R").upper()
            for s in (lee, esc):
                if s not in alfabeto:
                    alfabeto.append(s)
            transiciones.append(_crear_transicion_mt(id_a_nombre[f_id], lee, id_a_nombre[t_id], esc, mov))

        return EspecificacionMT(
            nombre=nombre,
            tipo_origen="Archivo JFLAP (.jff)",
            estados=estados,
            alfabeto_cinta=alfabeto,
            simbolo_blanco=blanco,
            estado_inicial=inicial,
            estados_finales=finales,
            transiciones=transiciones,
        )

    if txt.startswith("{"):
        data = json.loads(txt)
        estados = list(data.get("estados", []))
        inicial = data.get("inicial") or data.get("estado_inicial") or (estados[0] if estados else "q0")
        finales = list(data.get("finales") or data.get("estados_aceptacion") or [])
        alfabeto = [blanco] + [s for s in data.get("alfabeto", []) if s != blanco]
        transiciones = []
        for t in data.get("transiciones", []):
            o = t["origen"]
            l = t.get("lee") or t.get("simbolo") or blanco
            d = t["destino"]
            e = t.get("escribe") or l
            m = (t.get("direccion") or t.get("movimiento") or "R").upper()
            for q in (o, d):
                if q not in estados:
                    estados.append(q)
            for s in (l, e):
                if s not in alfabeto:
                    alfabeto.append(s)
            transiciones.append(_crear_transicion_mt(o, l, d, e, m))

        return EspecificacionMT(
            nombre=nombre,
            tipo_origen="Archivo JSON",
            estados=estados,
            alfabeto_cinta=alfabeto,
            simbolo_blanco=blanco,
            estado_inicial=inicial,
            estados_finales=finales,
            transiciones=transiciones,
        )

    estados = []
    inicial = None
    finales = []
    alfabeto = [blanco]
    transiciones = []
    en_trans = False

    for raw in txt.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        low = ln.lower()
        if low.startswith("estados:"):
            estados = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("inicial:"):
            inicial = ln.split(":", 1)[1].strip()
        elif low.startswith("finales:"):
            finales = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("transiciones:"):
            en_trans = True
        elif en_trans or "->" in ln:
            if "->" not in ln:
                raise ErrorCodificacionMTU(f"Falta '->' en la línea: {ln}")
            izq, der = ln.split("->", 1)
            p_izq = [p.strip() for p in izq.split(",")]
            p_der = [p.strip() for p in der.split(",")]
            if len(p_izq) != 2 or len(p_der) != 3:
                raise ErrorCodificacionMTU(
                    f"Sintaxis esperada: 'q_origen, lee -> q_destino, escribe, dir'. Recibido: {ln}"
                )
            o, l = p_izq[0], (p_izq[1] or blanco)
            d, e, m = p_der[0], (p_der[1] or blanco), p_der[2].upper()
            if m not in ("L", "R", "S"):
                raise ErrorCodificacionMTU(f"Dirección inválida '{m}' (usa L, R o S).")
            for q in (o, d):
                if q not in estados:
                    estados.append(q)
            for s in (l, e):
                if s not in alfabeto:
                    alfabeto.append(s)
            transiciones.append(_crear_transicion_mt(o, l, d, e, m))

    if not estados:
        raise ErrorCodificacionMTU("Debes definir al menos un estado.")
    if not inicial:
        inicial = estados[0]
    if not transiciones:
        raise ErrorCodificacionMTU("Debes definir al menos una transición.")

    return EspecificacionMT(
        nombre=nombre,
        tipo_origen="Definición Manual",
        estados=estados,
        alfabeto_cinta=alfabeto,
        simbolo_blanco=blanco,
        estado_inicial=inicial,
        estados_finales=finales,
        transiciones=transiciones,
    )


def _exportar_mt_1cinta_jflap(spec: EspecificacionMT) -> str:
    structure = ET.Element("structure")
    ET.SubElement(structure, "type").text = "turing"
    automaton = ET.SubElement(structure, "automaton")

    nombre_a_id: Dict[str, str] = {}
    n = max(len(spec.estados), 1)
    for idx, q in enumerate(spec.estados):
        sid = str(idx)
        nombre_a_id[q] = sid
        ang = (2 * math.pi * idx / n) - math.pi
        st_el = ET.SubElement(automaton, "state", id=sid, name=q)
        ET.SubElement(st_el, "x").text = str(round(240.0 + 120.0 * math.cos(ang), 1))
        ET.SubElement(st_el, "y").text = str(round(180.0 + 120.0 * math.sin(ang), 1))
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
        if t.lee != blanco:
            r_el.text = t.lee
        w_el = ET.SubElement(tr_el, "write")
        if t.escribe != blanco:
            w_el.text = t.escribe
        ET.SubElement(tr_el, "move").text = _obtener_movimiento(t)

    raw = ET.tostring(structure, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def _dibujar_diagrama_mt(spec: EspecificacionMT) -> cv.Canvas:
    ancho, alto = 390, 240
    estados = list(spec.estados)
    n = max(len(estados), 1)
    cx, cy = ancho / 2, alto / 2
    radio_layout = min(ancho, alto) * 0.32
    radio_nodo = 19

    posiciones: Dict[str, Tuple[float, float]] = {}
    for i, q in enumerate(estados):
        ang = (2 * math.pi * i / n) - math.pi
        posiciones[q] = (cx + radio_layout * math.cos(ang), cy + radio_layout * math.sin(ang))

    formas: List[cv.Shape] = []
    paint_linea = ft.Paint(color=ft.Colors.CYAN_300, stroke_width=1.5, style=ft.PaintingStyle.STROKE)
    paint_nodo = ft.Paint(color=ft.Colors.BLUE_GREY_900, style=ft.PaintingStyle.FILL)
    paint_borde = ft.Paint(color=ft.Colors.CYAN_400, stroke_width=2, style=ft.PaintingStyle.STROKE)
    paint_final = ft.Paint(color=ft.Colors.GREEN_400, stroke_width=2, style=ft.PaintingStyle.STROKE)

    aristas: Dict[Tuple[str, str], List[str]] = {}
    for t in spec.transiciones:
        etiq = f"{t.lee}→{t.escribe},{_obtener_movimiento(t)}"
        aristas.setdefault((t.origen, t.destino), []).append(etiq)

    for (u, v), etiquetas in aristas.items():
        if u not in posiciones or v not in posiciones:
            continue
        x1, y1 = posiciones[u]
        x2, y2 = posiciones[v]
        txt = " | ".join(etiquetas[:2]) + (" ..." if len(etiquetas) > 2 else "")
        if u == v:
            formas.append(cv.Arc(x1 - 14, y1 - 40, 28, 28, 0, 2 * math.pi, paint=paint_linea))
            formas.append(
                cv.Text(
                    x1,
                    y1 - 50,
                    txt,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=9, color=ft.Colors.AMBER_200, font_family="monospace"),
                )
            )
        else:
            formas.append(cv.Line(x1, y1, x2, y2, paint=paint_linea))
            formas.append(
                cv.Text(
                    (x1 + x2) / 2,
                    (y1 + y2) / 2 - 8,
                    txt,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=9, color=ft.Colors.AMBER_200, font_family="monospace"),
                )
            )

    if spec.estado_inicial in posiciones:
        ix, iy = posiciones[spec.estado_inicial]
        formas.append(cv.Line(ix - 36, iy, ix - radio_nodo, iy, paint=paint_final))

    for q, (px, py) in posiciones.items():
        formas.append(cv.Circle(px, py, radio_nodo, paint=paint_nodo))
        formas.append(cv.Circle(px, py, radio_nodo, paint=paint_borde))
        if q in spec.estados_finales:
            formas.append(cv.Circle(px, py, radio_nodo - 4, paint=paint_final))
        formas.append(
            cv.Text(
                px,
                py,
                q,
                alignment=ft.Alignment.CENTER,
                style=ft.TextStyle(size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            )
        )

    return cv.Canvas(shapes=formas, width=ancho, height=alto)


def _decodificar_y_simular_mtu(cadena_mtu: str, max_pasos: int = 2000) -> dict:
    s = (cadena_mtu or "").strip()
    if not s or "D" not in s or "F" not in s:
        raise ErrorCodificacionMTU("La cadena MTU debe contener los delimitadores 'D' y 'F'.")

    idx_d = s.index("D")
    idx_f = s.index("F")
    if idx_f < idx_d:
        raise ErrorCodificacionMTU("El delimitador 'F' aparece antes que 'D'.")

    bloque_w = s[:idx_d]
    bloque_reglas = s[idx_d + 1 : idx_f]
    bloque_finales = s[idx_f + 1 :]

    def unario_a_int(tok: str) -> int:
        if not tok or any(ch != "1" for ch in tok):
            raise ErrorCodificacionMTU(f"Token unario inválido en cadena MTU: '{tok}'")
        return len(tok)

    simbolos_w: List[int] = []
    if bloque_w:
        for tok in bloque_w.split("0"):
            if tok:
                simbolos_w.append(unario_a_int(tok))

    transiciones: Dict[Tuple[int, int], Tuple[int, int, int]] = {}
    for regla_raw in bloque_reglas.split("D"):
        if not regla_raw:
            continue
        partes = regla_raw.split("0")
        if len(partes) != 5:
            raise ErrorCodificacionMTU(f"Regla MTU mal formada (se esperaban 5 campos): '{regla_raw}'")
        qi, x, qj, y, d = [unario_a_int(p) for p in partes]
        transiciones[(qi, x)] = (qj, y, d)

    finales = set()
    for fin_raw in bloque_finales.split("F"):
        if fin_raw:
            finales.add(unario_a_int(fin_raw))

    cinta: Dict[int, int] = {i: val for i, val in enumerate(simbolos_w)}
    estado_actual = 1
    cabezal = 0
    pasos = 0
    traza: List[str] = []

    def snapshot() -> str:
        indices = list(cinta.keys()) + [cabezal]
        lo, hi = min(indices), max(indices)
        celdas = []
        for idx in range(lo, hi + 1):
            v = cinta.get(idx, 1)
            tok = "1" * v
            celdas.append(f"[{tok}]" if idx == cabezal else f" {tok} ")
        return f"Paso {pasos} | Estado q({estado_actual}) | Cinta 1 (trabajo): {''.join(celdas)}"

    traza.append(snapshot())

    while pasos < max_pasos:
        if estado_actual in finales:
            return {
                "aceptada": True,
                "pasos": pasos,
                "mensaje": f"ACEPTADA por la MTU en {pasos} paso(s) (estado final q({estado_actual})).",
                "traza": traza,
            }

        leido = cinta.get(cabezal, 1)
        regla = transiciones.get((estado_actual, leido))
        if regla is None:
            return {
                "aceptada": False,
                "pasos": pasos,
                "mensaje": f"RECHAZADA por la MTU en {pasos} paso(s): sin transición para (q({estado_actual}), {'1'*leido}).",
                "traza": traza,
            }

        qj, y, d = regla
        cinta[cabezal] = y
        if d == 1:
            cabezal -= 1
        elif d == 2:
            cabezal += 1
        estado_actual = qj
        pasos += 1
        traza.append(snapshot())

    return {
        "aceptada": False,
        "pasos": pasos,
        "mensaje": f"Detenida al alcanzar el límite de {max_pasos} pasos.",
        "traza": traza,
    }


def crear_vista_mtu(
    page: ft.Page,
    upload_dir: str,
    parsear_automata_fn: Callable,
    notificar_fn: Callable[[ft.Page, str, bool], None],
) -> ft.Control:
    """
    Construye la vista de la Práctica 9 con la cadena codificada corriendo de izquierda
    a derecha hasta topar con el diagrama (donde hace el salto de línea) y los botones encima.
    """

    estado_p9 = {
        "spec": None,       # type: Optional[EspecificacionMT]
        "cadena_mtu": "",
    }

    txt_banner = ft.Text("", size=13, expand=True)
    icono_banner = ft.Icon(ft.Icons.INFO_OUTLINE, size=20)
    banner = ft.Container(
        visible=False,
        padding=10,
        border_radius=8,
        content=ft.Row([icono_banner, txt_banner], spacing=10),
    )

    def mostrar_banner(msg: str, es_error: bool = False):
        banner.visible = True
        banner.bgcolor = (
            ft.Colors.with_opacity(0.14, ft.Colors.RED_400)
            if es_error
            else ft.Colors.with_opacity(0.14, ft.Colors.GREEN_400)
        )
        banner.border = ft.Border.all(1, ft.Colors.RED_400 if es_error else ft.Colors.GREEN_400)
        icono_banner.name = ft.Icons.ERROR_OUTLINE if es_error else ft.Icons.CHECK_CIRCLE_OUTLINE
        icono_banner.color = ft.Colors.RED_400 if es_error else ft.Colors.GREEN_400
        txt_banner.value = msg
        txt_banner.color = ft.Colors.RED_200 if es_error else ft.Colors.GREEN_200

    dd_origen = ft.Dropdown(
        label="Origen de la máquina o lenguaje",
        value="archivo",
        width=285,
        options=[
            ft.dropdown.Option("archivo", "1. Cargar archivo (.jff / .json / .xml)"),
            ft.dropdown.Option("manual", "2. Definir MT manualmente"),
        ],
    )

    txt_cadena_w = ft.TextField(
        label="Cadena de entrada w (vacío = ε)",
        value="ab",
        hint_text="Ej: ab",
        prefix_icon=ft.Icons.INPUT,
        width=240,
        text_style=ft.TextStyle(font_family="monospace", size=13),
    )

    txt_editor_manual = ft.TextField(
        label="Definición manual de MT (q_origen, lee -> q_destino, escribe, dir)",
        visible=False,
        multiline=True,
        min_lines=5,
        max_lines=8,
        value=(
            "estados: q5, q2\n"
            "inicial: q5\n"
            "finales: q2\n"
            "transiciones:\n"
            "q5, a -> q5, b, R\n"
            "q5, b -> q5, b, L\n"
            "q5, □ -> q2, □, R"
        ),
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    lbl_subtitulo_carga = ft.Text(
        "Ejemplo cargado (w = ab)",
        size=12,
        italic=True,
        color=ft.Colors.GREY_400,
    )

    contenedor_diagrama = ft.Container(
        width=410,
        height=280,
        border_radius=10,
        padding=10,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
    )

    lbl_resumen_modelo = ft.Text("", size=13, weight=ft.FontWeight.W_500)
    lbl_diccionarios_resumen = ft.Text("", size=12, color=ft.Colors.CYAN_300, font_family="monospace")

    # Dentro de ft.Row(controls=[txt_cadena_mtu]), expand=True estira la caja a todo el ancho
    # disponible hasta el borde del diagrama y hace el salto de línea justo al topar con él.
    txt_cadena_mtu = ft.TextField(
        label="Cadena codificada MTU: <w><Reglas D...><Finales F...>",
        read_only=True,
        multiline=True,
        min_lines=1,
        max_lines=6,
        expand=True,
        text_style=ft.TextStyle(font_family="monospace", weight=ft.FontWeight.BOLD, size=14),
    )

    tabla_transiciones = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Transición δ", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("qi", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Lee (x)", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("qj", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Escribe (y)", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Dir", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Código MTU correspondiente", weight=ft.FontWeight.BOLD)),
        ],
        rows=[],
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=6,
        heading_row_height=38,
        data_row_min_height=34,
    )

    txt_entrada_simulador_mtu = ft.TextField(
        label="Cadena codificada completa para simular en la MTU",
        multiline=True,
        min_lines=1,
        max_lines=4,
        expand=True,
        text_style=ft.TextStyle(font_family="monospace", size=13),
    )
    lbl_veredicto_mtu = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
    txt_traza_mtu = ft.TextField(
        label="Ejecución de la Máquina de Turing Universal (Cinta 1: trabajo)",
        read_only=True,
        multiline=True,
        min_lines=4,
        max_lines=8,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    seccion_simulador_mtu = ft.Container(
        visible=False,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=10,
        padding=14,
        content=ft.Column(
            spacing=10,
            controls=[
                ft.Text(
                    "Simulador de Máquina de Turing Universal (MTU)",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row(controls=[txt_entrada_simulador_mtu]),
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Button(
                            "Ejecutar Simulación MTU",
                            icon=ft.Icons.PLAY_ARROW,
                            on_click=lambda _: ejecutar_simulacion_mtu_click(),
                        ),
                    ],
                ),
                lbl_veredicto_mtu,
                txt_traza_mtu,
            ],
        ),
    )

    def _actualizar_codificacion(actualizar_pagina: bool = True):
        spec = estado_p9["spec"]
        if not spec:
            return

        w_val = txt_cadena_w.value or ""
        try:
            res = transcribir_a_mtu(spec, cadena_w=w_val)
            estado_p9["cadena_mtu"] = res.cadena_mtu
            txt_cadena_mtu.value = res.cadena_mtu
            txt_entrada_simulador_mtu.value = res.cadena_mtu

            lbl_resumen_modelo.value = (
                f"Modelo: '{spec.nombre}'  |  |Q|={len(spec.estados)}, "
                f"|Γ|={len(spec.alfabeto_cinta)}, |δ|={len(spec.transiciones)}, |F|={len(spec.estados_finales)}"
            )

            mapa_q = getattr(res, "mapa_estados", None) or {q: "1" * (i + 1) for i, q in enumerate(spec.estados)}
            mapa_g = getattr(res, "mapa_simbolos", None) or {s: "1" * (i + 1) for i, s in enumerate(spec.alfabeto_cinta)}
            q_txt = ", ".join(f"{k}:{v}" for k, v in mapa_q.items())
            g_txt = ", ".join(f"{k}:{v}" for k, v in mapa_g.items())
            lbl_diccionarios_resumen.value = f"Estados Q → [{q_txt}]  |  Alfabeto Γ → [{g_txt}]"

            mapa_dir = {"L": "1", "R": "11", "S": "111"}
            filas: List[ft.DataRow] = []
            for t in spec.transiciones:
                mov = _obtener_movimiento(t)
                c_qi = mapa_q.get(t.origen, "1")
                c_x = mapa_g.get(t.lee, "1")
                c_qj = mapa_q.get(t.destino, "1")
                c_y = mapa_g.get(t.escribe, "1")
                c_d = mapa_dir.get(mov, "11")
                cod_regla = f"{c_qi}0{c_x}0{c_qj}0{c_y}0{c_d}"
                filas.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(f"δ({t.origen}, {t.lee})", font_family="monospace")),
                            ft.DataCell(ft.Text(f"{t.origen} ({c_qi})", font_family="monospace")),
                            ft.DataCell(ft.Text(f"{t.lee} ({c_x})", font_family="monospace")),
                            ft.DataCell(ft.Text(f"{t.destino} ({c_qj})", font_family="monospace")),
                            ft.DataCell(ft.Text(f"{t.escribe} ({c_y})", font_family="monospace")),
                            ft.DataCell(ft.Text(f"{mov} ({c_d})", font_family="monospace")),
                            ft.DataCell(
                                ft.Text(
                                    cod_regla,
                                    font_family="monospace",
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.AMBER_300,
                                )
                            ),
                        ]
                    )
                )
            tabla_transiciones.rows = filas

            contenedor_diagrama.content = ft.Column(
                spacing=4,
                controls=[
                    ft.Text(
                        f"Diagrama: {spec.nombre}",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                    ),
                    _dibujar_diagrama_mt(spec),
                ],
            )

            mostrar_banner(f"Cadena MTU generada ({len(res.cadena_mtu)} caracteres).", es_error=False)
        except Exception as exc:
            mostrar_banner(f"Error de codificación MTU: {exc}", es_error=True)

        if actualizar_pagina:
            page.update()

    txt_cadena_w.on_change = lambda _: _actualizar_codificacion(True)

    def al_cambiar_origen(e):
        es_manual = dd_origen.value == "manual"
        txt_editor_manual.visible = es_manual
        btn_cargar_archivo.visible = not es_manual
        btn_compilar_manual.visible = es_manual
        page.update()

    dd_origen.on_select = al_cambiar_origen

    def compilar_manual_click(e):
        try:
            spec = _parsear_mt_manual_o_archivo(txt_editor_manual.value or "", nombre="MT Definida Manualmente")
            estado_p9["spec"] = spec
            lbl_subtitulo_carga.value = f"Definición manual compilada (w = {txt_cadena_w.value or 'ε'})"
            _actualizar_codificacion(True)
        except Exception as exc:
            mostrar_banner(str(exc), es_error=True)
            page.update()

    def cargar_ejemplo_click(e):
        spec_ej, w_ej = _ejemplo_mt_sustitucion()
        estado_p9["spec"] = spec_ej
        txt_cadena_w.value = w_ej
        lbl_subtitulo_carga.value = f"Ejemplo cargado (w = {w_ej})"
        _actualizar_codificacion(True)

    def on_upload_mtu(e: ft.FilePickerUploadEvent):
        if e.progress == 1.0:
            ruta = os.path.join(upload_dir, e.file_name)
            try:
                if os.path.exists(ruta):
                    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
                        contenido = f.read()
                    spec = _parsear_mt_manual_o_archivo(contenido, nombre=e.file_name)
                    estado_p9["spec"] = spec
                    lbl_subtitulo_carga.value = f"Archivo '{e.file_name}' cargado (w = {txt_cadena_w.value or 'ε'})"
                    _actualizar_codificacion(True)
            except Exception as ex:
                mostrar_banner(f"Error al cargar archivo: {ex}", es_error=True)
                page.update()

    picker_import = ft.FilePicker()
    picker_import.on_upload = on_upload_mtu
    picker_export = ft.FilePicker()
    page.services.extend([picker_import, picker_export])

    async def cargar_archivo_click(e):
        try:
            archivos = await picker_import.pick_files(
                dialog_title="Cargar Máquina de Turing (.jff, .json, .xml)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.ANY,
            )
            if not archivos:
                return
            arch = archivos[0]
            if getattr(arch, "path", None):
                with open(arch.path, "r", encoding="utf-8", errors="replace") as f:
                    contenido = f.read()
                spec = _parsear_mt_manual_o_archivo(contenido, nombre=arch.name)
                estado_p9["spec"] = spec
                lbl_subtitulo_carga.value = f"Archivo '{arch.name}' cargado (w = {txt_cadena_w.value or 'ε'})"
                _actualizar_codificacion(True)
                return

            upload_url = page.get_upload_url(arch.name, 600)
            await picker_import.upload([ft.FilePickerUploadFile(name=arch.name, upload_url=upload_url)])
        except Exception as ex:
            mostrar_banner(f"Error al abrir archivo: {ex}", es_error=True)
            page.update()

    def copiar_cadena_click(e):
        page.set_clipboard(estado_p9["cadena_mtu"] or "")
        notificar_fn(page, "Cadena codificada MTU copiada al portapapeles.", False)

    async def descargar_txt_click(e):
        try:
            reporte = (
                f"{lbl_resumen_modelo.value}\n"
                f"{lbl_diccionarios_resumen.value}\n\n"
                f"Cadena codificada MTU:\n{estado_p9['cadena_mtu']}\n"
            )
            await picker_export.save_file(
                dialog_title="Exportar codificación MTU (.txt)",
                file_name="codificacion_mtu.txt",
                src_bytes=reporte.encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["txt"],
            )
            notificar_fn(page, "Archivo TXT exportado.", False)
        except Exception as ex:
            notificar_fn(page, f"Error al exportar TXT: {ex}", True)

    async def descargar_jff_click(e):
        spec = estado_p9["spec"]
        if not spec:
            return
        try:
            xml_out = _exportar_mt_1cinta_jflap(spec)
            await picker_export.save_file(
                dialog_title="Exportar Máquina de Turing a JFLAP (.jff)",
                file_name="maquina_turing_mtu.jff",
                src_bytes=xml_out.encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jff"],
            )
            notificar_fn(page, "Archivo JFLAP (.jff) exportado.", False)
        except Exception as ex:
            notificar_fn(page, f"Error al exportar JFLAP: {ex}", True)

    def enviar_a_simulador_mtu(e):
        txt_entrada_simulador_mtu.value = estado_p9["cadena_mtu"]
        seccion_simulador_mtu.visible = True
        ejecutar_simulacion_mtu_click()

    def ejecutar_simulacion_mtu_click():
        try:
            res = _decodificar_y_simular_mtu(txt_entrada_simulador_mtu.value or "")
            lbl_veredicto_mtu.value = res["mensaje"]
            lbl_veredicto_mtu.color = ft.Colors.GREEN_300 if res["aceptada"] else ft.Colors.RED_300
            txt_traza_mtu.value = "\n".join(res["traza"])
        except Exception as exc:
            lbl_veredicto_mtu.value = f"Error: {exc}"
            lbl_veredicto_mtu.color = ft.Colors.RED_300
            txt_traza_mtu.value = ""
        page.update()

    btn_cargar_archivo = ft.OutlinedButton(
        "Cargar archivo (.jff / .json / .xml)",
        icon=ft.Icons.UPLOAD_FILE,
        on_click=cargar_archivo_click,
    )
    btn_compilar_manual = ft.Button(
        "Codificar MT Manual",
        icon=ft.Icons.CHECK,
        visible=False,
        on_click=compilar_manual_click,
    )

    spec_init, w_init = _ejemplo_mt_sustitucion()
    estado_p9["spec"] = spec_init
    txt_cadena_w.value = w_init
    _actualizar_codificacion(actualizar_pagina=False)

    return ft.Column(
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
        spacing=12,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.MEMORY, size=26, color=ft.Colors.CYAN_300),
                    ft.Text(
                        "Práctica 9: Codificador y Simulador de Máquina de Turing Universal (MTU)",
                        size=19,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
            banner,
            # SECCIÓN SUPERIOR: CONTROLES + CADENA CORRIDA HASTA EL DIAGRAMA A LA DERECHA
            ft.Container(
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=10,
                padding=14,
                content=ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=16,
                    controls=[
                        ft.Column(
                            expand=True,
                            spacing=10,
                            controls=[
                                ft.Row(
                                    wrap=True,
                                    spacing=10,
                                    controls=[dd_origen, txt_cadena_w],
                                ),
                                ft.Row(
                                    wrap=True,
                                    spacing=8,
                                    controls=[
                                        btn_cargar_archivo,
                                        btn_compilar_manual,
                                        ft.OutlinedButton(
                                            "Cargar Ejemplo",
                                            icon=ft.Icons.FORMAT_LIST_BULLETED,
                                            on_click=cargar_ejemplo_click,
                                        ),
                                    ],
                                ),
                                lbl_subtitulo_carga,
                                txt_editor_manual,
                                ft.Divider(height=6),
                                lbl_resumen_modelo,
                                ft.Row(
                                    wrap=True,
                                    spacing=8,
                                    controls=[
                                        ft.Button(
                                            "Copiar",
                                            icon=ft.Icons.CONTENT_COPY,
                                            on_click=copiar_cadena_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Exportar TXT",
                                            icon=ft.Icons.DOWNLOAD,
                                            on_click=descargar_txt_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Exportar JFLAP (.jff)",
                                            icon=ft.Icons.SAVE_ALT,
                                            on_click=descargar_jff_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Probar en MTU ↓",
                                            icon=ft.Icons.PLAY_CIRCLE_OUTLINE,
                                            on_click=enviar_a_simulador_mtu,
                                        ),
                                    ],
                                ),
                                ft.Row(controls=[txt_cadena_mtu]),
                                lbl_diccionarios_resumen,
                            ],
                        ),
                        contenedor_diagrama,
                    ],
                ),
            ),
            # TABLA DE TRANSICIONES Y CÓDIGO UNARIO
            ft.Container(
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=10,
                padding=14,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Text(
                            "Tabla de Transiciones y Código Unario Correspondiente",
                            size=14,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Row(scroll=ft.ScrollMode.AUTO, controls=[tabla_transiciones]),
                    ],
                ),
            ),
            seccion_simulador_mtu,
        ],
    )