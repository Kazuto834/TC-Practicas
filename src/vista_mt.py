"""
Ventana / Pestaña independiente para Máquinas de Turing (1, 2 o k cintas).
Compatible con flet[web]==0.86.5.
"""

from __future__ import annotations

import math
import os
from typing import Callable, Dict, List, Optional, Tuple
import flet as ft
import flet.canvas as cv

from codificacion_mtu import ErrorCodificacionMTU, transcribir_a_mtu
from jflap_mt import exportar_mt_multicinta_jflap, importar_mt_multicinta_jflap
from motor_mt import (
    EspecificacionMTMulticinta,
    EstadoEjecucionMulticinta,
    ejemplo_mt_1_cinta,
    ejemplo_mt_3_cintas,
    ejemplo_mt_doble_cinta,
    ejecutar_mt_completa,
    iniciar_ejecucion_mt,
    parsear_mt_texto,
    paso_mt_multicinta,
    reducir_multicinta_a_1cinta,
)


def _dibujar_mt_multicinta(spec: EspecificacionMTMulticinta, estado_activo: Optional[str] = None) -> cv.Canvas:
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
    paint_linea = ft.Paint(color=ft.Colors.CYAN_300, stroke_width=1.5, style=ft.PaintingStyle.STROKE)
    paint_nodo = ft.Paint(color=ft.Colors.BLUE_GREY_900, style=ft.PaintingStyle.FILL)
    paint_activo = ft.Paint(color=ft.Colors.AMBER_800, style=ft.PaintingStyle.FILL)
    paint_borde = ft.Paint(color=ft.Colors.CYAN_400, stroke_width=2, style=ft.PaintingStyle.STROKE)
    paint_final = ft.Paint(color=ft.Colors.GREEN_400, stroke_width=2, style=ft.PaintingStyle.STROKE)

    aristas: Dict[Tuple[str, str], List[str]] = {}
    for t in spec.transiciones:
        etiq = f"{','.join(t.lee)}→{','.join(t.escribe)}|{','.join(t.mueve)}"
        aristas.setdefault((t.origen, t.destino), []).append(etiq)

    for (u, v), etiquetas in aristas.items():
        if u not in posiciones or v not in posiciones:
            continue
        x1, y1 = posiciones[u]
        x2, y2 = posiciones[v]
        texto_etiq = " ; ".join(etiquetas[:2]) + (" ..." if len(etiquetas) > 2 else "")

        if u == v:
            formas.append(cv.Arc(x1 - 15, y1 - 42, 30, 30, 0, 2 * math.pi, paint=paint_linea))
            formas.append(
                cv.Text(
                    x1,
                    y1 - 52,
                    texto_etiq,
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
                    texto_etiq,
                    alignment=ft.Alignment.CENTER,
                    style=ft.TextStyle(size=9, color=ft.Colors.AMBER_200, font_family="monospace"),
                )
            )

    if spec.estado_inicial in posiciones:
        ix, iy = posiciones[spec.estado_inicial]
        formas.append(cv.Line(ix - 36, iy, ix - radio_nodo, iy, paint=paint_final))

    for q, (px, py) in posiciones.items():
        relleno = paint_activo if q == estado_activo else paint_nodo
        formas.append(cv.Circle(px, py, radio_nodo, paint=relleno))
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


def crear_vista_mt(
    page: ft.Page,
    upload_dir: str,
    notificar_fn: Callable[[ft.Page, str, bool], None],
) -> ft.Control:
    """Construye la vista independiente para Máquinas de Turing de 1, 2 o k cintas."""

    estado_mt = {
        "spec": None,       # type: Optional[EspecificacionMTMulticinta]
        "ejecucion": None,  # type: Optional[EstadoEjecucionMulticinta]
    }

    txt_banner = ft.Text("", size=13, expand=True)
    icono_banner = ft.Icon(ft.Icons.INFO_OUTLINE, size=20)
    banner = ft.Container(
        visible=False,
        padding=10,
        border_radius=8,
        content=ft.Row([icono_banner, txt_banner], spacing=10),
    )

    def mostrar_mensaje(msg: str, es_error: bool = False, actualizar_pagina: bool = True):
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
        if actualizar_pagina:
            page.update()

    txt_definicion_mt = ft.TextField(
        label="Definición de Máquina de Turing (1, 2 o k cintas)",
        multiline=True,
        min_lines=8,
        max_lines=12,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    contenedor_diagrama = ft.Container(
        width=430,
        height=305,
        border_radius=10,
        padding=10,
        bgcolor=ft.Colors.TRANSPARENT,
    )

    lbl_modo_activo = ft.Text("", size=13, weight=ft.FontWeight.W_600, color=ft.Colors.AMBER_300)
    columna_entradas_cintas = ft.Column(spacing=8)
    campos_entrada_cinta: List[ft.TextField] = []

    columna_visual_cintas = ft.Column(spacing=8)
    lbl_estado_simulacion = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
    txt_historial_mt = ft.TextField(
        label="Historial de configuraciones (cintas y cabezales)",
        read_only=True,
        multiline=True,
        min_lines=4,
        max_lines=8,
        text_style=ft.TextStyle(font_family="monospace", size=12),
    )

    seccion_reduccion_mtu = ft.Container(
        visible=False,
        border=ft.Border.all(1, ft.Colors.CYAN_400),
        border_radius=10,
        padding=14,
        bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.CYAN_400),
        content=ft.Column(spacing=8),
    )

    def _sincronizar_editor_desde_spec(spec: EspecificacionMTMulticinta):
        lineas_txt = [
            f"cintas: {spec.num_cintas}",
            f"estados: {', '.join(spec.estados)}",
            f"inicial: {spec.estado_inicial}",
            f"finales: {', '.join(spec.estados_finales)}",
            "transiciones:",
        ]
        for t in spec.transiciones:
            lineas_txt.append(
                f"{t.origen} | {', '.join(t.lee)} -> {t.destino} | {', '.join(t.escribe)} | {', '.join(t.mueve)}"
            )
        txt_definicion_mt.value = "\n".join(lineas_txt)

    def _actualizar_vista_cintas(actualizar_pagina: bool = True):
        spec = estado_mt["spec"]
        ej = estado_mt["ejecucion"]
        if not spec or not ej:
            return

        lbl_modo_activo.value = (
            f"Máquina activa: {spec.nombre}  |  Cintas: {spec.num_cintas}  |  "
            f"Estado actual: {ej.estado_actual}  |  Pasos ejecutados: {ej.pasos}"
        )
        lbl_estado_simulacion.value = ej.mensaje
        lbl_estado_simulacion.color = (
            ft.Colors.GREEN_300
            if (ej.detenida and ej.aceptada)
            else (ft.Colors.RED_300 if ej.detenida else ft.Colors.CYAN_200)
        )

        blanco = spec.simbolo_blanco or "□"
        filas_cintas: List[ft.Control] = []

        for idx in range(spec.num_cintas):
            cinta = ej.cintas[idx]
            cab = ej.cabezales[idx]
            indices = list(cinta.keys()) + [cab]
            lo, hi = min(indices) - 2, max(indices) + 2

            celdas: List[ft.Control] = [
                ft.Container(
                    width=82,
                    padding=6,
                    content=ft.Text(f"Cinta {idx + 1}:", weight=ft.FontWeight.BOLD, size=12),
                )
            ]
            for pos in range(lo, hi + 1):
                simb = cinta.get(pos, blanco)
                es_cabezal = pos == cab
                celdas.append(
                    ft.Container(
                        width=34,
                        height=34,
                        alignment=ft.Alignment.CENTER,
                        border_radius=5,
                        bgcolor=ft.Colors.AMBER_800 if es_cabezal else ft.Colors.BLUE_GREY_900,
                        border=ft.Border.all(
                            2 if es_cabezal else 1,
                            ft.Colors.AMBER_300 if es_cabezal else ft.Colors.OUTLINE_VARIANT,
                        ),
                        content=ft.Text(
                            simb,
                            font_family="monospace",
                            weight=ft.FontWeight.BOLD,
                            size=13,
                        ),
                    )
                )

            filas_cintas.append(ft.Row(scroll=ft.ScrollMode.AUTO, spacing=4, controls=celdas))

        columna_visual_cintas.controls = filas_cintas
        txt_historial_mt.value = "\n".join(ej.historial)

        contenedor_diagrama.border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
        contenedor_diagrama.content = ft.Column(
            spacing=4,
            controls=[
                ft.Text(
                    f"Diagrama ({spec.num_cintas} cinta{'s' if spec.num_cintas > 1 else ''}): {spec.nombre}",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.CYAN_300,
                ),
                _dibujar_mt_multicinta(spec, estado_activo=ej.estado_actual),
            ],
        )
        if actualizar_pagina:
            page.update()

    def _preparar_campos_cintas(spec: EspecificacionMTMulticinta, valores_iniciales: Optional[List[str]] = None):
        previos = [tf.value or "" for tf in campos_entrada_cinta]
        campos_entrada_cinta.clear()
        controles_fila: List[ft.Control] = []

        for i in range(spec.num_cintas):
            if valores_iniciales is not None:
                val_i = valores_iniciales[i] if i < len(valores_iniciales) else ""
            else:
                val_i = previos[i] if i < len(previos) else ""

            tf = ft.TextField(
                label=f"Entrada Cinta {i + 1}" + (" (principal)" if i == 0 else " (auxiliar)"),
                value=val_i,
                hint_text="vacío = □",
                width=220,
                text_style=ft.TextStyle(font_family="monospace", size=13),
                on_change=lambda _: reiniciar_cintas_click(None),
            )
            campos_entrada_cinta.append(tf)
            controles_fila.append(tf)

        columna_entradas_cintas.controls = [
            ft.Row(wrap=True, spacing=10, controls=controles_fila)
        ]

    def cargar_especificacion_en_simulador(
        spec: EspecificacionMTMulticinta,
        entradas_defecto: Optional[List[str]] = None,
        silencioso: bool = False,
        actualizar_pagina: bool = True,
    ):
        estado_mt["spec"] = spec
        _preparar_campos_cintas(spec, entradas_defecto)
        entradas_actuales = [tf.value or "" for tf in campos_entrada_cinta]
        estado_mt["ejecucion"] = iniciar_ejecucion_mt(spec, entradas_actuales)
        seccion_reduccion_mtu.visible = False
        _actualizar_vista_cintas(actualizar_pagina=actualizar_pagina)
        if not silencioso:
            mostrar_mensaje(
                f"MT cargada: '{spec.nombre}' ({spec.num_cintas} cinta{'s' if spec.num_cintas > 1 else ''}, {len(spec.estados)} estados).",
                es_error=False,
                actualizar_pagina=actualizar_pagina,
            )

    def on_upload_jff_mt(e: ft.FilePickerUploadEvent):
        if e.progress == 1.0:
            ruta = os.path.join(upload_dir, e.file_name)
            try:
                if os.path.exists(ruta):
                    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
                        contenido = f.read()
                    spec = importar_mt_multicinta_jflap(contenido, nombre_archivo=e.file_name)
                    _sincronizar_editor_desde_spec(spec)
                    cargar_especificacion_en_simulador(spec)
            except Exception as ex:
                mostrar_mensaje(f"Error al importar .jff: {ex}", es_error=True)

    picker_importar_jff = ft.FilePicker()
    picker_importar_jff.on_upload = on_upload_jff_mt
    picker_exportar_jff = ft.FilePicker()
    page.services.extend([picker_importar_jff, picker_exportar_jff])

    async def importar_jff_click(e):
        try:
            archivos = await picker_importar_jff.pick_files(
                dialog_title="Importar Máquina de Turing JFLAP (.jff)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.ANY,
            )
            if not archivos:
                return
            arch = archivos[0]
            if getattr(arch, "path", None):
                with open(arch.path, "r", encoding="utf-8", errors="replace") as f:
                    contenido = f.read()
                spec = importar_mt_multicinta_jflap(contenido, nombre_archivo=arch.name)
                _sincronizar_editor_desde_spec(spec)
                cargar_especificacion_en_simulador(spec)
                return

            upload_url = page.get_upload_url(arch.name, 600)
            await picker_importar_jff.upload([ft.FilePickerUploadFile(name=arch.name, upload_url=upload_url)])
        except Exception as ex:
            mostrar_mensaje(f"Error al importar archivo .jff: {ex}", es_error=True)

    async def exportar_jff_click(e):
        spec = estado_mt["spec"]
        if not spec:
            mostrar_mensaje("Primero carga o compila una Máquina de Turing.", es_error=True)
            return
        try:
            xml_out = exportar_mt_multicinta_jflap(spec)
            await picker_exportar_jff.save_file(
                dialog_title="Exportar MT a JFLAP (.jff)",
                file_name=f"mt_{spec.num_cintas}cintas.jff",
                src_bytes=xml_out.encode("utf-8"),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jff"],
            )
            notificar_fn(page, f"MT de {spec.num_cintas} cinta(s) exportada a .jff.", False)
        except Exception as ex:
            mostrar_mensaje(f"Error al exportar .jff: {ex}", es_error=True)

    def compilar_editor_click(e):
        try:
            spec = parsear_mt_texto(txt_definicion_mt.value or "", nombre="MT Definida en Editor")
            cargar_especificacion_en_simulador(spec, entradas_defecto=None)
        except ErrorCodificacionMTU as exc:
            mostrar_mensaje(str(exc), es_error=True)

    def cargar_ejemplo_1_click(e):
        spec_ej, entradas_ej = ejemplo_mt_1_cinta()
        _sincronizar_editor_desde_spec(spec_ej)
        cargar_especificacion_en_simulador(spec_ej, entradas_defecto=entradas_ej)

    def cargar_ejemplo_2_click(e):
        spec_ej, entradas_ej = ejemplo_mt_doble_cinta()
        _sincronizar_editor_desde_spec(spec_ej)
        cargar_especificacion_en_simulador(spec_ej, entradas_defecto=entradas_ej)

    def cargar_ejemplo_3_click(e):
        spec_ej, entradas_ej = ejemplo_mt_3_cintas()
        _sincronizar_editor_desde_spec(spec_ej)
        cargar_especificacion_en_simulador(spec_ej, entradas_defecto=entradas_ej)

    def reiniciar_cintas_click(e):
        spec = estado_mt["spec"]
        if not spec:
            return
        entradas = [tf.value or "" for tf in campos_entrada_cinta]
        estado_mt["ejecucion"] = iniciar_ejecucion_mt(spec, entradas)
        _actualizar_vista_cintas()
        if e is not None:
            notificar_fn(page, "Cintas reiniciadas a posición inicial (paso 0).", False)

    def paso_siguiente_click(e):
        spec = estado_mt["spec"]
        ej = estado_mt["ejecucion"]
        if not spec or not ej:
            return
        if ej.detenida:
            notificar_fn(page, "La máquina ya se detuvo. Pulsa 'Reiniciar cintas' para volver a empezar.", True)
            return
        paso_mt_multicinta(spec, ej)
        _actualizar_vista_cintas()

    def ejecutar_todo_click(e):
        spec = estado_mt["spec"]
        if not spec:
            return
        entradas = [tf.value or "" for tf in campos_entrada_cinta]
        estado_mt["ejecucion"] = ejecutar_mt_completa(spec, entradas)
        _actualizar_vista_cintas()

    def reducir_y_codificar_mtu_click(e):
        spec = estado_mt["spec"]
        if not spec:
            return
        try:
            spec_1c = reducir_multicinta_a_1cinta(spec)
            w_principal = campos_entrada_cinta[0].value if campos_entrada_cinta else ""
            res_mtu = transcribir_a_mtu(spec_1c, cadena_w=w_principal or "")

            txt_cod = ft.TextField(
                label=f"Cadena MTU equivalente ({spec.num_cintas}→1 cinta, {len(res_mtu.cadena_mtu)} caracteres)",
                value=res_mtu.cadena_mtu,
                read_only=True,
                multiline=True,
                min_lines=1,
                max_lines=4,
                text_style=ft.TextStyle(font_family="monospace", size=13, weight=ft.FontWeight.BOLD),
            )

            muestra_trans = "\n".join(
                f"  δ({t.origen}, {t.lee}) → ({t.destino}, {t.escribe}, {getattr(t, 'direccion', getattr(t, 'movimiento', 'R'))})"
                for t in spec_1c.transiciones[:12]
            )
            if len(spec_1c.transiciones) > 12:
                muestra_trans += f"\n  ... ({len(spec_1c.transiciones) - 12} transiciones más)"

            txt_detalle_1c = ft.TextField(
                label=f"MT Equivalente de 1 Cinta ({len(spec_1c.estados)} estados, {len(spec_1c.transiciones)} transiciones)",
                value=muestra_trans,
                read_only=True,
                multiline=True,
                min_lines=4,
                max_lines=8,
                text_style=ft.TextStyle(font_family="monospace", size=12),
            )

            nota_txt = spec_1c.notas[0] if spec_1c.notas else ""
            seccion_reduccion_mtu.content = ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.CYAN_300, size=20),
                            ft.Text(
                                f"Reducción completada: {spec.num_cintas} cinta(s) → MT equivalente de 1 cinta",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.CYAN_200,
                            ),
                            ft.Button(
                                "Copiar cadena MTU",
                                icon=ft.Icons.CONTENT_COPY,
                                on_click=lambda _: (
                                    page.set_clipboard(res_mtu.cadena_mtu),
                                    notificar_fn(page, "Cadena MTU copiada al portapapeles.", False),
                                ),
                            ),
                        ],
                    ),
                    ft.Text(nota_txt, size=12, color=ft.Colors.GREY_300),
                    txt_cod,
                    txt_detalle_1c,
                ],
            )
            seccion_reduccion_mtu.visible = True
            mostrar_mensaje(
                f"Reducción exitosa: MT de {spec.num_cintas} cinta(s) convertida a 1 cinta ({len(spec_1c.estados)} estados) y codificada a MTU.",
                es_error=False,
            )
        except Exception as exc:
            mostrar_mensaje(f"Error al reducir/codificar a MTU: {exc}", es_error=True)

    # Inicializar por defecto con el ejemplo de doble cinta
    spec_inicial, entradas_iniciales = ejemplo_mt_doble_cinta()
    _sincronizar_editor_desde_spec(spec_inicial)
    cargar_especificacion_en_simulador(
        spec_inicial,
        entradas_defecto=entradas_iniciales,
        silencioso=True,
        actualizar_pagina=False,
    )

    return ft.Column(
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
        spacing=12,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.DEVELOPER_BOARD, size=26, color=ft.Colors.AMBER_400),
                    ft.Text(
                        "Simulador de Máquinas de Turing (1, 2 o k Cintas)",
                        size=19,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
            banner,
            # SECCIÓN 1: EDITOR DE REGLAS + EJEMPLOS (1, 2 Y 3 CINTAS) + DIAGRAMA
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
                                    spacing=8,
                                    controls=[
                                        ft.Button(
                                            "Cargar en Simulador",
                                            icon=ft.Icons.CHECK,
                                            on_click=compilar_editor_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Ejemplo 1 Cinta",
                                            icon=ft.Icons.LOOKS_ONE,
                                            on_click=cargar_ejemplo_1_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Ejemplo 2 Cintas",
                                            icon=ft.Icons.LOOKS_TWO,
                                            on_click=cargar_ejemplo_2_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Ejemplo 3 Cintas",
                                            icon=ft.Icons.LOOKS_3,
                                            on_click=cargar_ejemplo_3_click,
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    wrap=True,
                                    spacing=8,
                                    controls=[
                                        ft.OutlinedButton(
                                            "Importar JFLAP (.jff)",
                                            icon=ft.Icons.UPLOAD_FILE,
                                            on_click=importar_jff_click,
                                        ),
                                        ft.OutlinedButton(
                                            "Exportar JFLAP (.jff)",
                                            icon=ft.Icons.SAVE_ALT,
                                            on_click=exportar_jff_click,
                                        ),
                                    ],
                                ),
                                txt_definicion_mt,
                            ],
                        ),
                        contenedor_diagrama,
                    ],
                ),
            ),
            # SECCIÓN 2: CINTAS VISUALES, EJECUCIÓN PASO A PASO Y REDUCCIÓN MTU
            ft.Container(
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=10,
                padding=14,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text("Cintas y Ejecución Paso a Paso", size=16, weight=ft.FontWeight.BOLD),
                        lbl_modo_activo,
                        columna_entradas_cintas,
                        ft.Row(
                            wrap=True,
                            spacing=8,
                            controls=[
                                ft.Button(
                                    "Paso siguiente",
                                    icon=ft.Icons.SKIP_NEXT,
                                    on_click=paso_siguiente_click,
                                ),
                                ft.Button(
                                    "Ejecutar completa",
                                    icon=ft.Icons.PLAY_ARROW,
                                    on_click=ejecutar_todo_click,
                                ),
                                ft.OutlinedButton(
                                    "Reiniciar cintas",
                                    icon=ft.Icons.REFRESH,
                                    on_click=reiniciar_cintas_click,
                                ),
                                ft.OutlinedButton(
                                    "Reducir (k→1 cinta) y Codificar MTU",
                                    icon=ft.Icons.MEMORY,
                                    on_click=reducir_y_codificar_mtu_click,
                                ),
                            ],
                        ),
                        lbl_estado_simulacion,
                        columna_visual_cintas,
                        txt_historial_mt,
                        seccion_reduccion_mtu,
                    ],
                ),
            ),
        ],
    )