"""
Ventana / Pestaña independiente para Autómatas de Pila (APD y APND).
Incluye editor de transiciones, diagrama con espacio reservado fijo a la derecha,
simulador paso a paso con pila visual y soporte JFLAP (.jff <type>pda</type>).
Compatible con flet[web]==0.86.5.
"""

from __future__ import annotations

import math
import os
from typing import Callable, Dict, List, Optional, Tuple
import flet as ft
import flet.canvas as cv

from motor_ap import (
    ConfiguracionAP,
    EspecificacionAP,
    ejemplo_ap_anbn,
    exportar_ap_jflap,
    importar_ap_jflap,
    parsear_ap_texto,
    simular_ap,
)


def _dibujar_ap_canvas(spec: EspecificacionAP, estado_activo: Optional[str] = None) -> cv.Canvas:
    ancho, alto = 410, 260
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
    paint_linea = ft.Paint(color=ft.Colors.PURPLE_200, stroke_width=1.5, style=ft.PaintingStyle.STROKE)
    paint_nodo = ft.Paint(color=ft.Colors.BLUE_GREY_900, style=ft.PaintingStyle.FILL)
    paint_activo = ft.Paint(color=ft.Colors.AMBER_800, style=ft.PaintingStyle.FILL)
    paint_borde = ft.Paint(color=ft.Colors.PURPLE_300, stroke_width=2, style=ft.PaintingStyle.STROKE)
    paint_final = ft.Paint(color=ft.Colors.GREEN_400, stroke_width=2, style=ft.PaintingStyle.STROKE)

    aristas: Dict[Tuple[str, str], List[str]] = {}
    for t in spec.transiciones:
        etiq = f"{t.entrada},{t.desapila}→{t.apila}"
        aristas.setdefault((t.origen, t.destino), []).append(etiq)

    for (u, v), etiquetas in aristas.items():
        if u not in posiciones or v not in posiciones:
            continue
        x1, y1 = posiciones[u]
        x2, y2 = posiciones[v]
        txt = " | ".join(etiquetas[:2]) + (" ..." if len(etiquetas) > 2 else "")
        if u == v:
            formas.append(cv.Arc(x1 - 15, y1 - 42, 30, 30, 0, 2 * math.pi, paint=paint_linea))
            formas.append(
                cv.Text(
                    x1,
                    y1 - 52,
                    txt,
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
                    txt,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=10, color=ft.Colors.AMBER_200, font_family="monospace"),
                )
            )

    if spec.estado_inicial in posiciones:
        ix, iy = posiciones[spec.estado_inicial]
        formas.append(cv.Line(ix - 36, iy, ix - radio_nodo, iy, paint=paint_final))

    for q, (px, py) in posiciones.items():
        formas.append(cv.Circle(px, py, radio_nodo, paint=paint_activo if q == estado_activo else paint_nodo))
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


def crear_vista_ap(
    page: ft.Page,
    upload_dir: str,
    notificar_fn: Callable[[ft.Page, str, bool], None],
) -> ft.Control:
    estado_ap = {
        "spec": None,       # type: Optional[EspecificacionAP]
        "camino": [],       # type: List[ConfiguracionAP]
        "paso_idx": 0,
        "aceptada": False,
        "mensaje": "",
    }

    txt_banner = ft.Text("", size=13, expand=True)
    icono_banner = ft.Icon(ft.Icons.INFO_OUTLINE, size=20)
    banner = ft.Container(
        visible=False,
        padding=10,
        border_radius=8,
        content=ft.Row([icono_banner, txt_banner], spacing=10),
    )

    def mostrar_mensaje(msg: str, es_error: bool = False):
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
        page.update()

    txt_editor_ap = ft.TextField(
        label="Definición del Autómata de Pila (origen, entrada, desapila -> destino, apila)",
        multiline=True,
        min_lines=8,
        max_lines=11,
        expand=True,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    dd_modo_aceptacion = ft.Dropdown(
        label="Criterio de aceptación",
        value="final",
        width=230,
        options=[
            ft.dropdown.Option("final", "Por Estado Final (F)"),
            ft.dropdown.Option("pila_vacia", "Por Pila Vacía (ε)"),
            ft.dropdown.Option("ambos", "Estado Final o Pila Vacía"),
        ],
    )

    contenedor_diagrama = ft.Container(
        width=430,
        height=305,
        border_radius=10,
        padding=10,
        bgcolor=ft.Colors.TRANSPARENT,
    )

    txt_cadena_ap = ft.TextField(
        label="Cadena de entrada w (vacío = λ)",
        hint_text="Ej: aaabbb",
        prefix_icon=ft.Icons.INPUT,
        width=280,
        text_style=ft.TextStyle(font_family="monospace", size=13),
    )

    lbl_veredicto_ap = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
    fila_pila_visual = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=6)
    lbl_consumo_cadena = ft.Text("", size=13, font_family="monospace", color=ft.Colors.AMBER_200)
    txt_traza_ap = ft.TextField(
        label="Traza de configuraciones instantáneas (Estado, Entrada restante, Pila)",
        read_only=True,
        multiline=True,
        min_lines=4,
        max_lines=8,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    def _refrescar_simulacion_visual():
        spec = estado_ap["spec"]
        camino: List[ConfiguracionAP] = estado_ap["camino"]
        if not spec or not camino:
            return

        idx = max(0, min(estado_ap["paso_idx"], len(camino) - 1))
        cfg = camino[idx]
        w = txt_cadena_ap.value or ""
        consumida = w[: cfg.indice_entrada]
        restante = w[cfg.indice_entrada :] or "λ"

        lbl_consumo_cadena.value = (
            f"Paso {idx}/{len(camino) - 1}  |  Estado: {cfg.estado}  |  "
            f"Leído: '{consumida or 'λ'}'  |  Por leer: '{restante}'  |  Regla: {cfg.regla_usada}"
        )

        # Renderizar pila de izquierda (TOPE) a derecha (FONDO)
        celdas_pila: List[ft.Control] = [
            ft.Text("Pila (Tope → Fondo):", weight=ft.FontWeight.BOLD, size=12)
        ]
        if not cfg.pila:
            celdas_pila.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                    border_radius=6,
                    bgcolor=ft.Colors.BLUE_GREY_900,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Text("ε (vacía)", font_family="monospace", size=12, color=ft.Colors.GREY_400),
                )
            )
        else:
            for pos_p, simb in enumerate(cfg.pila):
                es_tope = pos_p == 0
                celdas_pila.append(
                    ft.Container(
                        width=36,
                        height=36,
                        alignment=ft.Alignment.CENTER,
                        border_radius=6,
                        bgcolor=ft.Colors.PURPLE_800 if es_tope else ft.Colors.BLUE_GREY_900,
                        border=ft.Border.all(
                            2 if es_tope else 1,
                            ft.Colors.AMBER_300 if es_tope else ft.Colors.PURPLE_300,
                        ),
                        content=ft.Text(simb, font_family="monospace", weight=ft.FontWeight.BOLD, size=13),
                    )
                )

        fila_pila_visual.controls = celdas_pila

        if idx == len(camino) - 1:
            lbl_veredicto_ap.value = estado_ap["mensaje"]
            lbl_veredicto_ap.color = ft.Colors.GREEN_300 if estado_ap["aceptada"] else ft.Colors.RED_300
        else:
            lbl_veredicto_ap.value = f"Ejecutando paso {idx} de {len(camino) - 1}..."
            lbl_veredicto_ap.color = ft.Colors.CYAN_200

        lineas_traza = []
        for i, c in enumerate(camino[: idx + 1]):
            rest = w[c.indice_entrada :] or "λ"
            pila_str = "".join(c.pila) if c.pila else "ε"
            lineas_traza.append(f"Paso {i}: ({c.estado}, {rest}, {pila_str})   [{c.regla_usada}]")
        txt_traza_ap.value = "\n".join(lineas_traza)

        contenedor_diagrama.border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
        contenedor_diagrama.content = ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    f"Diagrama AP: {spec.nombre}",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.PURPLE_200,
                ),
                _dibujar_ap_canvas(spec, estado_activo=cfg.estado),
            ],
        )
        page.update()

    def evaluar_ap(ir_al_final: bool = True):
        spec = estado_ap["spec"]
        if not spec:
            return
        spec.modo_aceptacion = dd_modo_aceptacion.value or "final"
        res = simular_ap(spec, txt_cadena_ap.value or "")
        estado_ap["camino"] = res["camino"]
        estado_ap["aceptada"] = res["aceptada"]
        estado_ap["mensaje"] = res["mensaje"]
        estado_ap["paso_idx"] = (len(res["camino"]) - 1) if ir_al_final else 0
        _refrescar_simulacion_visual()

    def compilar_ap_click(e):
        try:
            spec = parsear_ap_texto(txt_editor_ap.value or "")
            spec.modo_aceptacion = dd_modo_aceptacion.value or "final"
            estado_ap["spec"] = spec
            evaluar_ap(ir_al_final=False)
            mostrar_mensaje(
                f"Autómata de Pila cargado ({len(spec.estados)} estados, {len(spec.transiciones)} transiciones).",
                es_error=False,
            )
        except Exception as exc:
            mostrar_mensaje(str(exc), es_error=True)

    def paso_ap_click(e):
        if not estado_ap["camino"]:
            evaluar_ap(ir_al_final=False)
            return
        if estado_ap["paso_idx"] < len(estado_ap["camino"]) - 1:
            estado_ap["paso_idx"] += 1
            _refrescar_simulacion_visual()

    def ejecutar_ap_click(e):
        evaluar_ap(ir_al_final=True)

    def reiniciar_ap_click(e):
        evaluar_ap(ir_al_final=False)

    def _sincronizar_texto_desde_spec(spec: EspecificacionAP):
        lineas = [
            f"estados: {', '.join(spec.estados)}",
            f"inicial: {spec.estado_inicial}",
            f"finales: {', '.join(spec.estados_finales)}",
            f"pila_inicial: {spec.simbolo_inicial_pila}",
            f"aceptacion: {spec.modo_aceptacion}",
            "transiciones:",
        ]
        for t in spec.transiciones:
            lineas.append(f"{t.origen}, {t.entrada}, {t.desapila} -> {t.destino}, {t.apila}")
        txt_editor_ap.value = "\n".join(lineas)
        dd_modo_aceptacion.value = spec.modo_aceptacion

    def cargar_ejemplo_ap_click(e):
        spec_ej, w_ej = ejemplo_ap_anbn()
        estado_ap["spec"] = spec_ej
        _sincronizar_texto_desde_spec(spec_ej)
        txt_cadena_ap.value = w_ej
        evaluar_ap(ir_al_final=False)
        mostrar_mensaje("Ejemplo de Autómata de Pila L = { a^n b^n } cargado.", es_error=False)

    # Importar / Exportar JFLAP (.jff)
    def on_upload_jff_ap(e: ft.FilePickerUploadEvent):
        if e.progress == 1.0:
            ruta = os.path.join(upload_dir, e.file_name)
            try:
                if os.path.exists(ruta):
                    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
                        contenido = f.read()
                    spec = importar_ap_jflap(contenido, nombre=e.file_name)
                    estado_ap["spec"] = spec
                    _sincronizar_texto_desde_spec(spec)
                    evaluar_ap(ir_al_final=False)
                    mostrar_mensaje(f"Archivo JFLAP '{e.file_name}' cargado.", es_error=False)
            except Exception as ex:
                mostrar_mensaje(f"Error al importar .jff: {ex}", es_error=True)

    picker_import_ap = ft.FilePicker()
    picker_import_ap.on_upload = on_upload_jff_ap
    picker_export_ap = ft.FilePicker()
    page.services.extend([picker_import_ap, picker_export_ap])

    async def importar_jff_ap_click(e):
        try:
            archivos = await picker_import_ap.pick_files(
                dialog_title="Importar Autómata de Pila JFLAP (.jff)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.ANY,
            )
            if not archivos:
                return
            arch = archivos[0]
            if getattr(arch, "path", None):
                with open(arch.path, "r", encoding="utf-8", errors="replace") as f:
                    contenido = f.read()
                spec = importar_ap_jflap(contenido, nombre=arch.name)
                estado_ap["spec"] = spec
                _sincronizar_texto_desde_spec(spec)
                evaluar_ap(ir_al_final=False)
                return

            upload_url = page.get_upload_url(arch.name, 600)
            await picker_import_ap.upload([ft.FilePickerUploadFile(name=arch.name, upload_url=upload_url)])
        except Exception as ex:
            mostrar_mensaje(f"Error al importar .jff: {ex}", es_error=True)

    async def exportar_jff_ap_click(e):
        spec = estado_ap["spec"]
        if not spec:
            return
        try:
            xml_out = exportar_ap_jflap(spec)
            await picker_export_ap.save_file(
                dialog_title="Exportar Autómata de Pila a JFLAP (.jff)",
                file_name="automata_pila.jff",
                src_bytes=xml_out.encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jff"],
            )
            notificar_fn(page, "Autómata de Pila exportado a JFLAP (.jff).", False)
        except Exception as ex:
            mostrar_mensaje(f"Error al exportar .jff: {ex}", es_error=True)

    # Inicializar con ejemplo L = {a^n b^n}
    spec_init, w_init = ejemplo_ap_anbn()
    estado_ap["spec"] = spec_init
    _sincronizar_texto_desde_spec(spec_init)
    txt_cadena_ap.value = w_init
    res_init = simular_ap(spec_init, w_init)
    estado_ap["camino"] = res_init["camino"]
    estado_ap["aceptada"] = res_init["aceptada"]
    estado_ap["mensaje"] = res_init["mensaje"]
    estado_ap["paso_idx"] = 0
    _refrescar_simulacion_visual()

    return ft.Column(
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
        spacing=12,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.LAYERS, size=26, color=ft.Colors.PURPLE_300),
                    ft.Text(
                        "Simulador de Autómatas de Pila (APD / APND)",
                        size=19,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
            banner,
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
                                txt_editor_ap,
                                ft.Row(
                                    wrap=True,
                                    spacing=8,
                                    controls=[
                                        dd_modo_aceptacion,
                                        ft.Button(
                                            "Cargar en Simulador",
                                            icon=ft.Icons.CHECK,
                                            on_click=compilar_ap_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Ejemplo a^n b^n",
                                            icon=ft.Icons.PLAYLIST_ADD_CHECK,
                                            on_click=cargar_ejemplo_ap_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Importar JFLAP (.jff)",
                                            icon=ft.Icons.UPLOAD_FILE,
                                            on_click=importar_jff_ap_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Exportar JFLAP (.jff)",
                                            icon=ft.Icons.SAVE_ALT,
                                            on_click=exportar_jff_ap_click,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        contenedor_diagrama,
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
                        ft.Text("Simulación de Pila y Cadena", size=16, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            wrap=True,
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                txt_cadena_ap,
                                ft.Button(
                                    "Paso siguiente",
                                    icon=ft.Icons.SKIP_NEXT,
                                    on_click=paso_ap_click,
                                ),
                                ft.Button(
                                    "Evaluar completa",
                                    icon=ft.Icons.PLAY_ARROW,
                                    on_click=ejecutar_ap_click,
                                ),
                                ft.OutlinedButton(
                                    "Reiniciar",
                                    icon=ft.Icons.REFRESH,
                                    on_click=reiniciar_ap_click,
                                ),
                            ],
                        ),
                        lbl_veredicto_ap,
                        lbl_consumo_cadena,
                        fila_pila_visual,
                        txt_traza_ap,
                    ],
                ),
            ),
        ],
    )