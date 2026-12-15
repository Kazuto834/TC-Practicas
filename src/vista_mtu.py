"""
Vista Flet modular para Práctica 9: Codificador y Simulador de Máquina de Turing Universal (MTU).
Soporta archivos .jff de MT (1 cinta o multicinta reducida automáticamente), ER,
Lenguajes (P1) y Autómatas (P2/P3).
Compatible con flet[web]==0.86.5 en Docker.
"""

from __future__ import annotations

import math
import os
from typing import Callable, Dict, List, Optional, Tuple
import flet as ft
import flet.canvas as cv

from codificacion_mtu import (
    ErrorCodificacionMTU,
    EspecificacionMT,
    ResultadoCodificacionMTU,
    cargar_jff_para_mtu,
    desde_expresion_regular,
    desde_lenguaje_o_operacion_p1,
    desde_objeto_automata,
    ejemplo_oficial_pdf,
    transcribir_a_mtu,
)
from jflap_mt import exportar_mt_jflap, importar_mt_jflap


# ==============================================================================
# INTÉRPRETE / SIMULADOR DE LA MÁQUINA DE TURING UNIVERSAL (MTU)
# ==============================================================================
def ejecutar_cadena_mtu(cadena_mtu: str, max_pasos: int = 3000) -> dict:
    """Decodifica <w><reglas D...><F...> y ejecuta la Máquina de Turing Universal."""
    cadena = (cadena_mtu or "").strip()
    if not cadena:
        raise ValueError("Ingresa una cadena codificada para ejecutar en la MTU.")

    idx_d = cadena.find("D")
    idx_f = cadena.find("F")
    if idx_d == -1 or idx_f == -1 or idx_f < idx_d:
        raise ValueError(
            "Formato inválido: la cadena debe incluir los bloques 'D...' (reglas) y 'F...' (finales)."
        )

    bloque_w = cadena[:idx_d]
    bloque_d = cadena[idx_d:idx_f]
    bloque_f = cadena[idx_f + 1 :]

    cinta: Dict[int, str] = {}
    if bloque_w:
        for pos, cod in enumerate(bloque_w.split("0")):
            if not cod or set(cod) != {"1"}:
                raise ValueError(f"Símbolo inválido en <w>: '{cod}'.")
            cinta[pos] = cod

    transiciones: Dict[Tuple[str, str], Tuple[str, str, str]] = {}
    reglas_raw = [r for r in bloque_d.split("D") if r]
    if not reglas_raw:
        raise ValueError("No se encontraron reglas de transición después de 'D'.")

    for regla in reglas_raw:
        partes = regla.split("0")
        if len(partes) != 5 or any(not p or set(p) != {"1"} for p in partes):
            raise ValueError(f"Regla mal formada: 'D{regla}'.")
        qi, x, qj, y, direccion = partes
        if direccion not in ("1", "11"):
            raise ValueError(f"Dirección inválida '{direccion}' en 'D{regla}' ('1'=L, '11'=R).")
        transiciones[(qi, x)] = (qj, y, direccion)

    finales = set()
    if bloque_f:
        for f_cod in bloque_f.split("0"):
            if f_cod:
                if set(f_cod) != {"1"}:
                    raise ValueError(f"Estado final inválido en <F>: '{f_cod}'.")
                finales.add(f_cod)

    estado_actual = "1"  # q0
    cabezal = 0
    traza: List[str] = []
    pasos = 0

    def render_cinta() -> str:
        indices = list(cinta.keys()) + [cabezal]
        lo, hi = min(indices), max(indices)
        celdas = []
        for i in range(lo, hi + 1):
            val = cinta.get(i, "1")
            etiq = "□" if val == "1" else f"s{len(val) - 1}"
            celdas.append(f"[{etiq}]" if i == cabezal else etiq)
        return " ".join(celdas)

    traza.append(f"Inicio | q0 | Cinta: {render_cinta()}")

    while pasos < max_pasos:
        if estado_actual in finales:
            break
        leido = cinta.get(cabezal, "1")
        clave = (estado_actual, leido)
        if clave not in transiciones:
            break

        qj, y, direccion = transiciones[clave]
        cinta[cabezal] = y
        cabezal += -1 if direccion == "1" else 1
        estado_actual = qj
        pasos += 1

        dir_txt = "L" if direccion == "1" else "R"
        traza.append(
            f"Paso {pasos}: δ(q{len(clave[0])-1}, {'□' if leido=='1' else 's'+str(len(leido)-1)}) "
            f"→ (q{len(qj)-1}, {'□' if y=='1' else 's'+str(len(y)-1)}, {dir_txt}) | Cinta: {render_cinta()}"
        )

    aceptada = estado_actual in finales
    return {
        "aceptada": aceptada,
        "detenida_por_limite": pasos >= max_pasos and not aceptada,
        "pasos": pasos,
        "estado_final": f"q{len(estado_actual) - 1}",
        "cinta_final": render_cinta(),
        "traza": traza,
    }


# ==============================================================================
# DIBUJO DEL AUTÓMATA / MT EN EL COSTADO DERECHO (ESPACIO RESERVADO)
# ==============================================================================
def _obtener_movimiento_transicion(t: object) -> str:
    for attr in ("movimiento", "dir", "direccion", "desplazamiento"):
        val = getattr(t, attr, None)
        if val is not None:
            return str(val)
    return ""


def _construir_canvas_maquina(spec: EspecificacionMT) -> cv.Canvas:
    ancho, alto = 410, 250
    estados = list(spec.estados)
    n = max(len(estados), 1)
    cx, cy = ancho / 2, alto / 2
    radio_layout = min(ancho, alto) * 0.33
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
        mov = _obtener_movimiento_transicion(t)
        etiq = f"{t.lee}→{t.escribe},{mov}" if mov else f"{t.lee}→{t.escribe}"
        aristas.setdefault((t.origen, t.destino), []).append(etiq)

    for (u, v), etiquetas in aristas.items():
        if u not in posiciones or v not in posiciones:
            continue
        x1, y1 = posiciones[u]
        x2, y2 = posiciones[v]
        texto_etiq = " | ".join(etiquetas[:2]) + (" ..." if len(etiquetas) > 2 else "")

        if u == v:
            formas.append(cv.Arc(x1 - 15, y1 - 42, 30, 30, 0, 2 * math.pi, paint=paint_linea))
            formas.append(
                cv.Text(
                    x1,
                    y1 - 52,
                    texto_etiq,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=10, color=ft.Colors.AMBER_200, font_family="monospace"),
                )
            )
        else:
            formas.append(cv.Line(x1, y1, x2, y2, paint=paint_linea))
            formas.append(
                cv.Text(
                    (x1 + x2) / 2,
                    (y1 + y2) / 2 - 8,
                    texto_etiq,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=10, color=ft.Colors.AMBER_200, font_family="monospace"),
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


# ==============================================================================
# VISTA PRINCIPAL
# ==============================================================================
def crear_vista_mtu(
    page: ft.Page,
    upload_dir: str,
    parsear_automata_fn: Callable[[str], object],
    notificar_fn: Callable[[ft.Page, str, bool], None],
) -> ft.Control:
    estado_vista = {
        "especificacion": None,  # type: Optional[EspecificacionMT]
        "resultado": None,       # type: Optional[ResultadoCodificacionMTU]
    }

    # ------------------------------------------------------------------
    # BANNER DE ESTADO
    # ------------------------------------------------------------------
    txt_banner = ft.Text("", size=13, expand=True)
    icono_banner = ft.Icon(ft.Icons.INFO_OUTLINE, size=20)
    banner_estado = ft.Container(
        visible=False,
        padding=10,
        border_radius=8,
        content=ft.Row([icono_banner, txt_banner], spacing=10),
    )

    def mostrar_mensaje(mensaje: str, es_error: bool = False):
        banner_estado.visible = True
        banner_estado.bgcolor = (
            ft.Colors.with_opacity(0.14, ft.Colors.RED_400)
            if es_error
            else ft.Colors.with_opacity(0.14, ft.Colors.GREEN_400)
        )
        banner_estado.border = ft.Border.all(
            1, ft.Colors.RED_400 if es_error else ft.Colors.GREEN_400
        )
        icono_banner.name = ft.Icons.ERROR_OUTLINE if es_error else ft.Icons.CHECK_CIRCLE_OUTLINE
        icono_banner.color = ft.Colors.RED_400 if es_error else ft.Colors.GREEN_400
        txt_banner.value = mensaje
        txt_banner.color = ft.Colors.RED_200 if es_error else ft.Colors.GREEN_200
        page.update()

    # ------------------------------------------------------------------
    # CONTROLES DE RESULTADO + TABLA DE TRANSICIONES + ESPACIO RESERVADO DERECHO
    # ------------------------------------------------------------------
    txt_cadena_w = ft.TextField(
        label="Cadena de entrada w (vacío = ε)",
        hint_text="Ej: ab  o  0011",
        prefix_icon=ft.Icons.INPUT,
        width=260,
    )

    txt_cadena_mtu = ft.TextField(
        label="Cadena codificada MTU: <w><Reglas D...><Finales F...>",
        read_only=True,
        multiline=False,
        expand=True,
        text_style=ft.TextStyle(font_family="monospace", weight=ft.FontWeight.BOLD, size=14),
    )

    lbl_resumen_modelo = ft.Text("", size=12, color=ft.Colors.GREY_300)
    lbl_diccionarios_resumen = ft.Text(
        "",
        size=12,
        font_family="monospace",
        color=ft.Colors.CYAN_200,
        selectable=True,
    )

    tabla_transiciones = ft.DataTable(
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=6,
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
    )

    # Espacio reservado fijo a la derecha: nunca cambia de tamaño ni desplaza controles
    contenedor_dibujo_derecho = ft.Container(
        width=430,
        height=295,
        border_radius=10,
        padding=10,
        bgcolor=ft.Colors.TRANSPARENT,
    )

    seccion_salida_codificacion = ft.Container(
        visible=False,
        padding=ft.Padding.only(top=8),
        content=ft.Column(
            spacing=10,
            controls=[
                lbl_resumen_modelo,
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        txt_cadena_mtu,
                        ft.Button(
                            "Copiar",
                            icon=ft.Icons.CONTENT_COPY,
                            on_click=lambda e: copiar_cadena_click(e),
                        ),
                        ft.OutlinedButton(
                            "Exportar TXT",
                            icon=ft.Icons.DOWNLOAD,
                            on_click=lambda e: descargar_txt_click(e),
                        ),
                        ft.OutlinedButton(
                            "Exportar JFLAP (.jff)",
                            icon=ft.Icons.SAVE_ALT,
                            on_click=lambda e: descargar_jff_click(e),
                        ),
                        ft.OutlinedButton(
                            "Probar en MTU ↓",
                            icon=ft.Icons.PLAY_CIRCLE_OUTLINE,
                            on_click=lambda e: enviar_a_simulador_mtu(e),
                        ),
                    ],
                ),
                lbl_diccionarios_resumen,
                ft.Text(
                    "Tabla de Transiciones y Código Unario Correspondiente",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row(scroll=ft.ScrollMode.AUTO, controls=[tabla_transiciones]),
            ],
        ),
    )

    def aplicar_especificacion(
        spec: EspecificacionMT,
        silencioso: bool = False,
        nombre_mostrado: Optional[str] = None,
    ):
        try:
            res = transcribir_a_mtu(spec, cadena_w=txt_cadena_w.value or "")
        except ErrorCodificacionMTU as exc:
            mostrar_mensaje(str(exc), es_error=True)
            return

        estado_vista["especificacion"] = spec
        estado_vista["resultado"] = res

        titulo_modelo = nombre_mostrado or spec.nombre
        txt_cadena_mtu.value = res.cadena_mtu
        lbl_resumen_modelo.value = (
            f"Modelo: '{titulo_modelo}' | "
            f"|Q|={len(spec.estados)}, |Γ|={len(res.mapa_simbolos)}, "
            f"|δ|={len(spec.transiciones)}, |F|={len(spec.estados_finales)}"
        )

        estados_txt = ", ".join(f"{q}:{c}" for q, c in res.mapa_estados.items())
        simbolos_txt = ", ".join(f"{s}:{c}" for s, c in res.mapa_simbolos.items())
        lbl_diccionarios_resumen.value = (
            f"Estados Q → [{estados_txt}]   |   Alfabeto Γ → [{simbolos_txt}]"
        )

        tabla_transiciones.rows = [
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(d.descripcion_formal, font_family="monospace")),
                    ft.DataCell(ft.Text(d.componentes["qi"], font_family="monospace")),
                    ft.DataCell(ft.Text(d.componentes["x"], font_family="monospace")),
                    ft.DataCell(ft.Text(d.componentes["qj"], font_family="monospace")),
                    ft.DataCell(ft.Text(d.componentes["y"], font_family="monospace")),
                    ft.DataCell(ft.Text(d.componentes["Dir"], font_family="monospace")),
                    ft.DataCell(
                        ft.Text(
                            d.codigo_mtu,
                            font_family="monospace",
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREEN_300,
                        )
                    ),
                ]
            )
            for d in res.transiciones_codificadas
        ]

        seccion_salida_codificacion.visible = True

        # Renderizar dentro del espacio derecho ya reservado sin alterar dimensiones
        contenedor_dibujo_derecho.border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
        contenedor_dibujo_derecho.content = ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    f"Diagrama: {titulo_modelo}",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.CYAN_300,
                ),
                _construir_canvas_maquina(spec),
            ],
        )

        if not silencioso:
            mostrar_mensaje(
                f"Cadena MTU generada ({len(res.cadena_mtu)} caracteres).",
                es_error=False,
            )
        page.update()

    txt_cadena_w.on_change = lambda _: (
        aplicar_especificacion(estado_vista["especificacion"], silencioso=True)
        if estado_vista["especificacion"] is not None
        else None
    )

    # ------------------------------------------------------------------
    # ARCHIVOS (.JFF 1 O VARIAS CINTAS, .JSON, .XML) Y DESCARGAS (.TXT / .JFF)
    # ------------------------------------------------------------------
    lbl_archivo_cargado = ft.Text(
        "Ningún archivo cargado (.jff de 1 o varias cintas, .json o .xml).",
        italic=True,
        size=12,
        color=ft.Colors.GREY_400,
    )

    def procesar_archivo_suite(nombre: str, contenido: str):
        try:
            ext = os.path.splitext(nombre.lower())[1]
            if "<type>turing</type>" in contenido:
                # Importa MT de 1, 2 o k cintas y la reduce automáticamente a 1 cinta si k >= 2
                spec = importar_mt_jflap(contenido, nombre_archivo=nombre)
            elif ext == ".jff":
                try:
                    spec = importar_mt_jflap(contenido, nombre_archivo=nombre)
                except ErrorCodificacionMTU:
                    spec = cargar_jff_para_mtu(contenido, nombre_archivo=nombre)
            else:
                try:
                    auto = parsear_automata_fn(contenido)
                    spec = desde_objeto_automata(
                        auto,
                        nombre=nombre,
                        tipo_origen=f"Archivo ({ext or 'XML/JSON'}) → AFD → MT",
                        forzar_minimizacion=True,
                    )
                except Exception:
                    spec = cargar_jff_para_mtu(contenido, nombre_archivo=nombre)

            lbl_archivo_cargado.value = f"Archivo activo: {nombre}"
            aplicar_especificacion(spec)
        except Exception as exc:
            mostrar_mensaje(f"No se pudo procesar '{nombre}': {exc}", es_error=True)

    def on_upload_archivo(e: ft.FilePickerUploadEvent):
        if e.progress == 1.0:
            ruta_local = os.path.join(upload_dir, e.file_name)
            try:
                if os.path.exists(ruta_local):
                    with open(ruta_local, "r", encoding="utf-8", errors="replace") as f:
                        contenido = f.read()
                    procesar_archivo_suite(e.file_name, contenido)
            except Exception as ex:
                mostrar_mensaje(f"Error leyendo archivo subido: {ex}", es_error=True)

    picker_archivo = ft.FilePicker()
    picker_archivo.on_upload = on_upload_archivo

    picker_guardar_txt = ft.FilePicker()
    picker_guardar_jff = ft.FilePicker()
    page.services.extend([picker_archivo, picker_guardar_txt, picker_guardar_jff])

    async def adjuntar_archivo_click(e):
        try:
            archivos = await picker_archivo.pick_files(
                dialog_title="Cargar archivo de la suite (.jff, .json, .xml)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.ANY,
            )
            if not archivos:
                return
            archivo = archivos[0]
            if getattr(archivo, "path", None):
                with open(archivo.path, "r", encoding="utf-8", errors="replace") as f:
                    contenido = f.read()
                procesar_archivo_suite(archivo.name, contenido)
                return

            upload_url = page.get_upload_url(archivo.name, 600)
            await picker_archivo.upload(
                [ft.FilePickerUploadFile(name=archivo.name, upload_url=upload_url)]
            )
        except Exception as ex:
            mostrar_mensaje(f"Error al cargar archivo: {ex}", es_error=True)

    async def descargar_txt_click(e):
        res = estado_vista["resultado"]
        if not res:
            mostrar_mensaje("Primero genera una cadena MTU para exportarla.", es_error=True)
            return
        try:
            lineas = [
                f"Modelo: {res.especificacion.nombre}",
                f"Entrada w: {res.cadena_entrada_original or 'ε'}",
                f"\nCadena codificada MTU:\n{res.cadena_mtu}",
                "\nEstados Q:",
                *[f"  {q} -> {cod}" for q, cod in res.mapa_estados.items()],
                "\nAlfabeto Γ:",
                *[f"  {s} -> {cod}" for s, cod in res.mapa_simbolos.items()],
                "\nTabla de transiciones y código:",
                *[f"  {d.descripcion_formal}  =>  {d.codigo_mtu}" for d in res.transiciones_codificadas],
            ]
            await picker_guardar_txt.save_file(
                dialog_title="Exportar cadena MTU a TXT",
                file_name="cadena_mtu.txt",
                src_bytes="\n".join(lineas).encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["txt"],
            )
            notificar_fn(page, "Exportación a TXT lista.", False)
        except Exception as ex:
            mostrar_mensaje(f"Error al exportar TXT: {ex}", es_error=True)

    async def descargar_jff_click(e):
        spec = estado_vista["especificacion"]
        if not spec:
            mostrar_mensaje(
                "Primero genera o carga una máquina para exportarla a JFLAP.",
                es_error=True,
            )
            return
        try:
            xml_jff = exportar_mt_jflap(spec)
            await picker_guardar_jff.save_file(
                dialog_title="Exportar Máquina de Turing a JFLAP (.jff)",
                file_name="maquina_turing.jff",
                src_bytes=xml_jff.encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jff"],
            )
            notificar_fn(page, "Archivo JFLAP (.jff) de Máquina de Turing exportado.", False)
        except Exception as ex:
            mostrar_mensaje(f"Error al exportar .jff: {ex}", es_error=True)

    def copiar_cadena_click(e):
        res = estado_vista["resultado"]
        if not res:
            return
        try:
            page.set_clipboard(res.cadena_mtu)
            notificar_fn(page, "Cadena MTU copiada al portapapeles.", False)
        except Exception:
            mostrar_mensaje("Selecciona el campo de texto y presiona Ctrl+C.", es_error=False)

    def cargar_ejemplo_click(e):
        spec_ej, w_ej = ejemplo_oficial_pdf()
        spec_ej.nombre = "Ejemplo (Sustituye 'a' por 'b')"
        txt_cadena_w.value = w_ej
        lbl_archivo_cargado.value = "Ejemplo cargado (w = ab)"
        aplicar_especificacion(spec_ej, nombre_mostrado="Ejemplo (Sustituye 'a' por 'b')")

    # ------------------------------------------------------------------
    # CAMPOS DINÁMICOS SEGÚN DESPLEGABLE
    # ------------------------------------------------------------------
    panel_opcion_archivo = ft.Column(
        visible=True,
        spacing=8,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Button(
                        "Cargar archivo (.jff / .json / .xml)",
                        icon=ft.Icons.UPLOAD_FILE,
                        on_click=adjuntar_archivo_click,
                    ),
                    ft.OutlinedButton(
                        "Cargar Ejemplo",
                        icon=ft.Icons.PLAYLIST_ADD_CHECK,
                        on_click=cargar_ejemplo_click,
                    ),
                ],
            ),
            lbl_archivo_cargado,
        ],
    )

    txt_er = ft.TextField(
        label="Expresión Regular",
        hint_text="Ej: (a+b)*abb",
        prefix_icon=ft.Icons.FUNCTIONS,
        expand=True,
    )
    panel_opcion_er = ft.Row(
        visible=False,
        spacing=10,
        controls=[
            txt_er,
            ft.Button(
                "Codificar ER",
                icon=ft.Icons.AUTO_FIX_HIGH,
                on_click=lambda _: _ejecutar_er(),
            ),
        ],
    )

    def _ejecutar_er():
        try:
            aplicar_especificacion(desde_expresion_regular(txt_er.value or ""))
        except ErrorCodificacionMTU as exc:
            mostrar_mensaje(str(exc), es_error=True)

    dd_op_p1 = ft.Dropdown(
        label="Operación P1",
        value="lenguaje_finito",
        width=220,
        options=[
            ft.dropdown.Option("lenguaje_finito", "Lenguaje L = {w1, w2...}"),
            ft.dropdown.Option("prefijos", "Prefijos de cadena s"),
            ft.dropdown.Option("sufijos", "Sufijos de cadena s"),
            ft.dropdown.Option("subcadenas", "Subcadenas de cadena s"),
            ft.dropdown.Option("kleene", "Cerradura Σ*"),
            ft.dropdown.Option("positiva", "Cerradura Σ+"),
        ],
    )
    txt_valor_p1 = ft.TextField(
        label="Palabras L (separadas por coma)",
        hint_text="Ej: a, ab, abb",
        expand=True,
    )

    def _al_cambiar_op_p1(e):
        op = dd_op_p1.value
        if op == "lenguaje_finito":
            txt_valor_p1.label = "Palabras L (separadas por coma)"
            txt_valor_p1.hint_text = "Ej: a, ab, abb"
        elif op in ("prefijos", "sufijos", "subcadenas"):
            txt_valor_p1.label = "Cadena base s"
            txt_valor_p1.hint_text = "Ej: abc"
        else:
            txt_valor_p1.label = "Alfabeto Σ (separado por coma)"
            txt_valor_p1.hint_text = "Ej: 0, 1"
        page.update()

    dd_op_p1.on_select = _al_cambiar_op_p1

    panel_opcion_lenguaje = ft.Row(
        visible=False,
        spacing=10,
        controls=[
            dd_op_p1,
            txt_valor_p1,
            ft.Button(
                "Codificar Lenguaje",
                icon=ft.Icons.CALCULATE,
                on_click=lambda _: _ejecutar_p1(),
            ),
        ],
    )

    def _ejecutar_p1():
        try:
            spec, _ = desde_lenguaje_o_operacion_p1(
                dd_op_p1.value or "lenguaje_finito", txt_valor_p1.value or ""
            )
            aplicar_especificacion(spec)
        except ErrorCodificacionMTU as exc:
            mostrar_mensaje(str(exc), es_error=True)

    txt_automata_directo = ft.TextField(
        label="Definición de Autómata (AFD / AFN / AFN-λ)",
        multiline=True,
        min_lines=4,
        max_lines=6,
        text_style=ft.TextStyle(font_family="monospace", size=12),
        value=(
            "estados: q0, q1\n"
            "alfabeto: a, b\n"
            "inicial: q0\n"
            "finales: q1\n"
            "transiciones:\n"
            "q0, a -> q1\n"
            "q1, b -> q1"
        ),
    )
    panel_opcion_automata = ft.Column(
        visible=False,
        spacing=8,
        controls=[
            txt_automata_directo,
            ft.Button(
                "Minimizar y Codificar Autómata",
                icon=ft.Icons.ACCOUNT_TREE,
                on_click=lambda _: _ejecutar_automata(),
            ),
        ],
    )

    def _ejecutar_automata():
        try:
            auto = parsear_automata_fn(txt_automata_directo.value or "")
            spec = desde_objeto_automata(
                auto,
                nombre="Autómata Escrito",
                tipo_origen="Autómata (P2/P3) → AFD → MT",
                forzar_minimizacion=True,
            )
            aplicar_especificacion(spec)
        except Exception as exc:
            mostrar_mensaje(f"Error en la definición del autómata: {exc}", es_error=True)

    dd_origen = ft.Dropdown(
        label="Origen de la máquina o lenguaje",
        value="archivo",
        width=310,
        options=[
            ft.dropdown.Option("archivo", "1. Cargar archivo (.jff / .json / .xml)"),
            ft.dropdown.Option("er", "2. Escribir Expresión Regular"),
            ft.dropdown.Option("lenguaje", "3. Escribir Lenguaje / Operación (P1)"),
            ft.dropdown.Option("automata", "4. Escribir Autómata (P2 / P3)"),
        ],
    )

    def _cambiar_origen_desplegable(e):
        val = dd_origen.value
        panel_opcion_archivo.visible = val == "archivo"
        panel_opcion_er.visible = val == "er"
        panel_opcion_lenguaje.visible = val == "lenguaje"
        panel_opcion_automata.visible = val == "automata"
        page.update()

    dd_origen.on_select = _cambiar_origen_desplegable

    # ------------------------------------------------------------------
    # SUBVENTANA: EJECUCIÓN / SIMULACIÓN EN LA MTU
    # ------------------------------------------------------------------
    txt_entrada_simulador_mtu = ft.TextField(
        label="Cadena codificada a ejecutar en la MTU (<w><reglas D...><F...>)",
        hint_text="Pega aquí la cadena codificada o usa 'Probar en MTU ↓'",
        multiline=False,
        expand=True,
        text_style=ft.TextStyle(font_family="monospace", size=13),
    )

    lbl_veredicto_mtu = ft.Text("", size=14, weight=ft.FontWeight.BOLD, visible=False)
    lbl_cinta_final_mtu = ft.Text(
        "",
        size=13,
        font_family="monospace",
        color=ft.Colors.AMBER_200,
        selectable=True,
        visible=False,
    )
    txt_traza_mtu = ft.TextField(
        label="Traza de ejecución de la MTU",
        read_only=True,
        multiline=True,
        min_lines=3,
        max_lines=7,
        visible=False,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    def enviar_a_simulador_mtu(e):
        if txt_cadena_mtu.value:
            txt_entrada_simulador_mtu.value = txt_cadena_mtu.value
            ejecutar_mtu_click(e)

    def ejecutar_mtu_click(e):
        try:
            res_sim = ejecutar_cadena_mtu(txt_entrada_simulador_mtu.value or "")
        except ValueError as exc:
            mostrar_mensaje(str(exc), es_error=True)
            return

        if res_sim["aceptada"]:
            lbl_veredicto_mtu.value = (
                f"ACEPTADA en {res_sim['pasos']} paso(s) — Estado de paro: {res_sim['estado_final']}"
            )
            lbl_veredicto_mtu.color = ft.Colors.GREEN_300
        elif res_sim["detenida_por_limite"]:
            lbl_veredicto_mtu.value = (
                f"DETENIDA POR LÍMITE DE PASOS ({res_sim['pasos']}) — Posible bucle infinito"
            )
            lbl_veredicto_mtu.color = ft.Colors.ORANGE_300
        else:
            lbl_veredicto_mtu.value = (
                f"RECHAZADA en {res_sim['pasos']} paso(s) — Estado final: {res_sim['estado_final']}"
            )
            lbl_veredicto_mtu.color = ft.Colors.RED_300

        lbl_veredicto_mtu.visible = True
        lbl_cinta_final_mtu.value = f"Cinta resultante: {res_sim['cinta_final']}"
        lbl_cinta_final_mtu.visible = True
        txt_traza_mtu.value = "\n".join(res_sim["traza"])
        txt_traza_mtu.visible = True
        page.update()

    # ------------------------------------------------------------------
    # ENSAMBLAJE FINAL
    # ------------------------------------------------------------------
    return ft.Column(
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
        spacing=12,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.MEMORY, size=26, color=ft.Colors.CYAN_400),
                    ft.Text(
                        "Práctica 9: Codificador y Simulador de Máquina de Turing Universal (MTU)",
                        size=19,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
            banner_estado,
            ft.Container(
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=10,
                padding=14,
                content=ft.Column(
                    spacing=12,
                    controls=[
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            spacing=16,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=12,
                                    controls=[
                                        ft.Row(
                                            spacing=10,
                                            controls=[dd_origen, txt_cadena_w],
                                        ),
                                        panel_opcion_archivo,
                                        panel_opcion_er,
                                        panel_opcion_lenguaje,
                                        panel_opcion_automata,
                                    ],
                                ),
                                contenedor_dibujo_derecho,
                            ],
                        ),
                        seccion_salida_codificacion,
                    ],
                ),
            ),
            ft.Container(
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=10,
                padding=14,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.TERMINAL, size=20, color=ft.Colors.AMBER_300),
                                ft.Text(
                                    "Ejecución en la Máquina de Turing Universal (MTU)",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=10,
                            controls=[
                                txt_entrada_simulador_mtu,
                                ft.Button(
                                    "Ejecutar en MTU",
                                    icon=ft.Icons.PLAY_ARROW,
                                    on_click=ejecutar_mtu_click,
                                ),
                            ],
                        ),
                        lbl_veredicto_mtu,
                        lbl_cinta_final_mtu,
                        txt_traza_mtu,
                    ],
                ),
            ),
        ],
    )