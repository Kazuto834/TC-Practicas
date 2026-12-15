"""
Motor de simulación para Máquinas de Turing de 1, 2 o k cintas (k >= 1)
y reducción constructiva de MT multicinta a MT equivalente de 1 cinta.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from codificacion_mtu import ErrorCodificacionMTU, EspecificacionMT, TransicionMT


@dataclass
class TransicionMulticinta:
    origen: str
    lee: Tuple[str, ...]        # Tupla de longitud num_cintas
    destino: str
    escribe: Tuple[str, ...]    # Tupla de longitud num_cintas
    mueve: Tuple[str, ...]      # Tupla de longitud num_cintas ('L', 'R', 'S')


@dataclass
class EspecificacionMTMulticinta:
    nombre: str
    num_cintas: int
    estados: List[str]
    alfabeto_cinta: List[str]
    simbolo_blanco: str
    estado_inicial: str
    estados_finales: List[str]
    transiciones: List[TransicionMulticinta]
    notas: List[str] = field(default_factory=list)


@dataclass
class EstadoEjecucionMulticinta:
    estado_actual: str
    cintas: List[Dict[int, str]]
    cabezales: List[int]
    pasos: int = 0
    detenida: bool = False
    aceptada: bool = False
    mensaje: str = "Listo para iniciar."
    historial: List[str] = field(default_factory=list)


def crear_transicion_1cinta(origen: str, lee: str, destino: str, escribe: str, mov: str) -> TransicionMT:
    campos = getattr(TransicionMT, "__dataclass_fields__", {})
    kwargs = {"origen": origen, "lee": lee, "destino": destino, "escribe": escribe}
    for candidato in ("direccion", "movimiento", "dir", "desplazamiento"):
        if candidato in campos:
            kwargs[candidato] = mov
            break
    return TransicionMT(**kwargs)


# ==============================================================================
# INICIALIZACIÓN Y SIMULACIÓN PASO A PASO DE MT DE k CINTAS
# ==============================================================================
def iniciar_ejecucion_mt(spec: EspecificacionMTMulticinta, entradas: List[str]) -> EstadoEjecucionMulticinta:
    k = spec.num_cintas
    blanco = spec.simbolo_blanco or "□"
    cintas: List[Dict[int, str]] = []
    cabezales: List[int] = [0] * k

    for i in range(k):
        cinta_i: Dict[int, str] = {}
        cadena_i = entradas[i] if i < len(entradas) else ""
        for pos, ch in enumerate(cadena_i):
            cinta_i[pos] = ch
        cintas.append(cinta_i)

    est = EstadoEjecucionMulticinta(
        estado_actual=spec.estado_inicial,
        cintas=cintas,
        cabezales=cabezales,
    )
    if spec.estado_inicial in spec.estados_finales:
        est.detenida = True
        est.aceptada = True
        est.mensaje = f"Aceptada inmediatamente en estado inicial '{spec.estado_inicial}'."
    est.historial.append(formatear_instantanea(spec, est))
    return est


def formatear_instantanea(spec: EspecificacionMTMulticinta, est: EstadoEjecucionMulticinta) -> str:
    blanco = spec.simbolo_blanco or "□"
    partes = [f"Paso {est.pasos} | Estado: {est.estado_actual}"]
    for i in range(spec.num_cintas):
        cinta = est.cintas[i]
        cab = est.cabezales[i]
        indices = list(cinta.keys()) + [cab]
        lo, hi = min(indices), max(indices)
        celdas = []
        for idx in range(lo, hi + 1):
            val = cinta.get(idx, blanco)
            celdas.append(f"[{val}]" if idx == cab else f" {val} ")
        partes.append(f"  Cinta {i+1}: {''.join(celdas)}")
    return "\n".join(partes)


def paso_mt_multicinta(spec: EspecificacionMTMulticinta, est: EstadoEjecucionMulticinta) -> EstadoEjecucionMulticinta:
    if est.detenida:
        return est

    if est.estado_actual in spec.estados_finales:
        est.detenida = True
        est.aceptada = True
        est.mensaje = f"ACEPTADA en {est.pasos} paso(s) (estado final '{est.estado_actual}')."
        return est

    blanco = spec.simbolo_blanco or "□"
    lectura_actual = tuple(
        est.cintas[i].get(est.cabezales[i], blanco) for i in range(spec.num_cintas)
    )

    regla_aplicable: Optional[TransicionMulticinta] = None
    for t in spec.transiciones:
        if t.origen == est.estado_actual and t.lee == lectura_actual:
            regla_aplicable = t
            break

    if regla_aplicable is None:
        est.detenida = True
        est.aceptada = est.estado_actual in spec.estados_finales
        est.mensaje = (
            f"{'ACEPTADA' if est.aceptada else 'RECHAZADA'} en {est.pasos} paso(s): "
            f"sin transición definida para δ({est.estado_actual}, {lectura_actual})."
        )
        return est

    for i in range(spec.num_cintas):
        est.cintas[i][est.cabezales[i]] = regla_aplicable.escribe[i]
        mov = regla_aplicable.mueve[i].upper()
        if mov == "L":
            est.cabezales[i] -= 1
        elif mov == "R":
            est.cabezales[i] += 1

    est.estado_actual = regla_aplicable.destino
    est.pasos += 1
    est.historial.append(formatear_instantanea(spec, est))

    if est.estado_actual in spec.estados_finales:
        est.detenida = True
        est.aceptada = True
        est.mensaje = f"ACEPTADA en {est.pasos} paso(s) al alcanzar '{est.estado_actual}'."
    else:
        est.mensaje = (
            f"Paso {est.pasos}: δ({regla_aplicable.origen}, {regla_aplicable.lee}) → "
            f"({regla_aplicable.destino}, {regla_aplicable.escribe}, {regla_aplicable.mueve})"
        )
    return est


def ejecutar_mt_completa(
    spec: EspecificacionMTMulticinta,
    entradas: List[str],
    max_pasos: int = 3000,
) -> EstadoEjecucionMulticinta:
    est = iniciar_ejecucion_mt(spec, entradas)
    while not est.detenida and est.pasos < max_pasos:
        paso_mt_multicinta(spec, est)
    if not est.detenida and est.pasos >= max_pasos:
        est.detenida = True
        est.aceptada = False
        est.mensaje = f"Detenida al alcanzar el límite de {max_pasos} pasos (posible ciclo infinito)."
    return est


# ==============================================================================
# PARSER DE TEXTO DIRECTO PARA MT MULTICINTA
# ==============================================================================
def parsear_mt_texto(texto: str, nombre: str = "MT Personalizada") -> EspecificacionMTMulticinta:
    lineas = [ln.strip() for ln in (texto or "").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lineas:
        raise ErrorCodificacionMTU("La definición de la Máquina de Turing está vacía.")

    num_cintas = 1
    estados: List[str] = []
    estado_inicial: Optional[str] = None
    estados_finales: List[str] = []
    transiciones: List[TransicionMulticinta] = []
    en_transiciones = False
    blanco = "□"
    alfabeto = [blanco]

    for ln in lineas:
        low = ln.lower()
        if low.startswith("cintas:"):
            try:
                num_cintas = int(ln.split(":", 1)[1].strip())
            except ValueError as exc:
                raise ErrorCodificacionMTU("El campo 'cintas:' debe ser un entero >= 1.") from exc
            if num_cintas < 1:
                raise ErrorCodificacionMTU("El número de cintas debe ser al menos 1.")
        elif low.startswith("estados:"):
            estados = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("inicial:"):
            estado_inicial = ln.split(":", 1)[1].strip()
        elif low.startswith("finales:"):
            estados_finales = [x.strip() for x in ln.split(":", 1)[1].split(",") if x.strip()]
        elif low.startswith("transiciones:"):
            en_transiciones = True
        elif en_transiciones or "->" in ln:
            if "->" not in ln:
                raise ErrorCodificacionMTU(f"Transición inválida (falta '->'): {ln}")
            izq, der = ln.split("->", 1)
            partes_izq = [p.strip() for p in izq.split("|")]
            partes_der = [p.strip() for p in der.split("|")]
            if len(partes_izq) != 2 or len(partes_der) != 3:
                raise ErrorCodificacionMTU(
                    f"Sintaxis esperada: 'q_origen | lee1, lee2 -> q_destino | esc1, esc2 | mov1, mov2'. Recibido: {ln}"
                )

            q_orig = partes_izq[0]
            lee_list = [s.strip() or blanco for s in partes_izq[1].split(",")]
            q_dest = partes_der[0]
            esc_list = [s.strip() or blanco for s in partes_der[1].split(",")]
            mov_list = [m.strip().upper() for m in partes_der[2].split(",")]

            if len(lee_list) != num_cintas or len(esc_list) != num_cintas or len(mov_list) != num_cintas:
                raise ErrorCodificacionMTU(
                    f"La transición '{ln}' no coincide con cintas={num_cintas}."
                )
            for m in mov_list:
                if m not in ("L", "R", "S"):
                    raise ErrorCodificacionMTU(f"Movimiento inválido '{m}' en '{ln}' (usa L, R o S).")

            for q in (q_orig, q_dest):
                if q not in estados:
                    estados.append(q)
            for s in lee_list + esc_list:
                if s not in alfabeto:
                    alfabeto.append(s)

            transiciones.append(
                TransicionMulticinta(
                    origen=q_orig,
                    lee=tuple(lee_list),
                    destino=q_dest,
                    escribe=tuple(esc_list),
                    mueve=tuple(mov_list),
                )
            )

    if not estados:
        raise ErrorCodificacionMTU("Debes especificar al menos un estado.")
    if not estado_inicial:
        estado_inicial = estados[0]
    if not transiciones:
        raise ErrorCodificacionMTU("Debes definir al menos una transición.")

    return EspecificacionMTMulticinta(
        nombre=nombre,
        num_cintas=num_cintas,
        estados=estados,
        alfabeto_cinta=alfabeto,
        simbolo_blanco=blanco,
        estado_inicial=estado_inicial,
        estados_finales=estados_finales,
        transiciones=transiciones,
    )


# ==============================================================================
# REDUCCIÓN FORMAL DE MT DE k CINTAS (k >= 2) A MT ESTÁNDAR DE 1 CINTA
# ==============================================================================
def reducir_multicinta_a_1cinta(spec: EspecificacionMTMulticinta) -> EspecificacionMT:
    k = spec.num_cintas
    blanco = spec.simbolo_blanco or "□"

    if k == 1:
        estados_1 = [spec.estado_inicial] + [q for q in spec.estados if q != spec.estado_inicial]
        trans_1: List[TransicionMT] = []
        contador_aux = 0
        for t in spec.transiciones:
            mov = t.mueve[0].upper()
            if mov in ("L", "R"):
                trans_1.append(crear_transicion_1cinta(t.origen, t.lee[0], t.destino, t.escribe[0], mov))
            else:
                q_aux = f"{t.origen}_s{contador_aux}"
                contador_aux += 1
                estados_1.append(q_aux)
                trans_1.append(crear_transicion_1cinta(t.origen, t.lee[0], q_aux, t.escribe[0], "R"))
                for s in spec.alfabeto_cinta:
                    trans_1.append(crear_transicion_1cinta(q_aux, s, t.destino, s, "L"))
        return EspecificacionMT(
            nombre=spec.nombre,
            tipo_origen="MT 1 Cinta",
            estados=estados_1,
            alfabeto_cinta=list(spec.alfabeto_cinta),
            simbolo_blanco=blanco,
            estado_inicial=spec.estado_inicial,
            estados_finales=list(spec.estados_finales),
            transiciones=trans_1,
        )

    simbolos_base = [s for s in spec.alfabeto_cinta if s != "#"]
    if blanco not in simbolos_base:
        simbolos_base.insert(0, blanco)

    simbolos_marcados = {s: f"{s}*" for s in simbolos_base}
    alfabeto_1 = [blanco, "#"] + [s for s in simbolos_base if s != blanco] + list(simbolos_marcados.values())

    estados_1: List[str] = ["q_init_0"]
    trans_1: List[TransicionMT] = []

    def add_estado(q: str) -> str:
        if q not in estados_1:
            estados_1.append(q)
        return q

    def add_tr(o: str, l: str, d: str, e: str, m: str):
        add_estado(o)
        add_estado(d)
        trans_1.append(crear_transicion_1cinta(o, l, d, e, m))

    add_tr("q_init_0", blanco, "q_init_vacio", "#", "R")
    for s in simbolos_base:
        if s != blanco:
            add_tr("q_init_0", s, f"q_shift_{s}", "#", "R")
            for s2 in simbolos_base:
                if s2 != blanco:
                    add_tr(f"q_shift_{s}", s2, f"q_shift_{s2}", s, "R")
            add_tr(f"q_shift_{s}", blanco, "q_init_fin_w", s, "R")

    add_tr("q_init_vacio", blanco, "q_init_fin_w", simbolos_marcados[blanco], "R")

    curr_init = "q_init_fin_w"
    for cinta_idx in range(2, k + 1):
        q_sep = f"q_init_sep_{cinta_idx}"
        q_blk = f"q_init_blk_{cinta_idx}"
        add_tr(curr_init, blanco, q_sep, "#", "R")
        add_tr(q_sep, blanco, q_blk, simbolos_marcados[blanco], "R")
        curr_init = q_blk

    q_marca_w1 = "q_init_marca_w1"
    add_tr(curr_init, blanco, q_marca_w1, "#", "L")

    for s in alfabeto_1:
        if s != "#":
            add_tr(q_marca_w1, s, q_marca_w1, s, "L")
    add_tr(q_marca_w1, "#", "q_init_primer_simb", "#", "R")

    q_rebobinar = f"reb_{spec.estado_inicial}"
    for s in simbolos_base:
        add_tr("q_init_primer_simb", s, q_rebobinar, simbolos_marcados[s], "L")
    add_tr("q_init_primer_simb", simbolos_marcados[blanco], q_rebobinar, simbolos_marcados[blanco], "L")

    for s in alfabeto_1:
        if s != "#":
            add_tr(q_rebobinar, s, q_rebobinar, s, "L")

    finales_1: List[str] = []
    for q in spec.estados:
        q_scan = f"scan_{q}_c1"
        add_estado(q_scan)
        if q == spec.estado_inicial:
            add_tr(q_rebobinar, "#", q_scan, "#", "R")
        if q in spec.estados_finales:
            finales_1.append(q_scan)

    trans_por_estado: Dict[str, List[TransicionMulticinta]] = {}
    for t in spec.transiciones:
        trans_por_estado.setdefault(t.origen, []).append(t)

    for q, lista_t in trans_por_estado.items():
        if q in spec.estados_finales:
            continue

        prefijos_validos = set()
        for t in lista_t:
            for length in range(k):
                prefijos_validos.add(t.lee[:length])

        for prefijo in sorted(prefijos_validos, key=len):
            cinta_actual = len(prefijo) + 1
            est_leyendo = f"scan_{q}_c{cinta_actual}_{'_'.join(prefijo)}" if prefijo else f"scan_{q}_c1"

            for s in simbolos_base:
                add_tr(est_leyendo, s, est_leyendo, s, "R")
            add_tr(est_leyendo, "#", est_leyendo, "#", "R")

            siguientes_simbolos = {t.lee[len(prefijo)] for t in lista_t if t.lee[: len(prefijo)] == prefijo}
            for s_leido in siguientes_simbolos:
                nuevo_prefijo = prefijo + (s_leido,)
                if len(nuevo_prefijo) < k:
                    sig_scan = f"scan_{q}_c{cinta_actual + 1}_{'_'.join(nuevo_prefijo)}"
                    salto_sep = f"salto_{q}_c{cinta_actual}_{'_'.join(nuevo_prefijo)}"
                    add_tr(est_leyendo, simbolos_marcados[s_leido], salto_sep, simbolos_marcados[s_leido], "R")
                    for s in simbolos_base:
                        add_tr(salto_sep, s, salto_sep, s, "R")
                    add_tr(salto_sep, "#", sig_scan, "#", "R")
                else:
                    regla = next(t for t in lista_t if t.lee == nuevo_prefijo)
                    est_upd_k = f"upd_{q}_{'_'.join(nuevo_prefijo)}_c{k}"
                    add_tr(est_leyendo, simbolos_marcados[s_leido], est_upd_k, simbolos_marcados[s_leido], "L")

                    for idx_c in range(k, 0, -1):
                        est_upd = f"upd_{q}_{'_'.join(nuevo_prefijo)}_c{idx_c}"
                        s_orig = regla.lee[idx_c - 1]
                        s_esc = regla.escribe[idx_c - 1]
                        mov = regla.mueve[idx_c - 1].upper()

                        for s in simbolos_base:
                            add_tr(est_upd, s, est_upd, s, "L")
                        add_tr(est_upd, "#", est_upd, "#", "L")

                        siguiente_fase = (
                            f"upd_{q}_{'_'.join(nuevo_prefijo)}_c{idx_c - 1}"
                            if idx_c > 1
                            else f"reb_{regla.destino}"
                        )
                        if idx_c == 1:
                            add_tr(f"reb_{regla.destino}", "#", f"scan_{regla.destino}_c1", "#", "R")
                            for s in alfabeto_1:
                                if s != "#":
                                    add_tr(f"reb_{regla.destino}", s, f"reb_{regla.destino}", s, "L")

                        if mov == "S":
                            add_tr(est_upd, simbolos_marcados[s_orig], siguiente_fase, simbolos_marcados[s_esc], "L")
                        elif mov == "L":
                            q_mov_l = f"{est_upd}_movL"
                            add_tr(est_upd, simbolos_marcados[s_orig], q_mov_l, s_esc, "L")
                            for s in simbolos_base:
                                add_tr(q_mov_l, s, siguiente_fase, simbolos_marcados[s], "L")
                            q_exp_l = f"{est_upd}_expL"
                            add_tr(q_mov_l, "#", q_exp_l, "#", "R")
                            add_tr(q_exp_l, s_esc, f"{q_exp_l}_push_{s_esc}", simbolos_marcados[blanco], "R")
                            for s_carry in alfabeto_1:
                                if s_carry != blanco:
                                    for s_cur in alfabeto_1:
                                        if s_cur != blanco:
                                            add_tr(f"{q_exp_l}_push_{s_carry}", s_cur, f"{q_exp_l}_push_{s_cur}", s_carry, "R")
                                    add_tr(f"{q_exp_l}_push_{s_carry}", blanco, siguiente_fase, s_carry, "L")
                        elif mov == "R":
                            q_mov_r = f"{est_upd}_movR"
                            add_tr(est_upd, simbolos_marcados[s_orig], q_mov_r, s_esc, "R")
                            for s in simbolos_base:
                                add_tr(q_mov_r, s, siguiente_fase, simbolos_marcados[s], "L")
                            q_exp_r = f"{est_upd}_expR"
                            add_tr(q_mov_r, "#", q_exp_r, simbolos_marcados[blanco], "R")
                            add_tr(q_exp_r, blanco, siguiente_fase, "#", "L")
                            for s_cur in alfabeto_1:
                                if s_cur != blanco:
                                    add_tr(q_exp_r, s_cur, f"{q_exp_r}_push_{s_cur}", "#", "R")
                            for s_carry in alfabeto_1:
                                if s_carry != blanco:
                                    for s_cur in alfabeto_1:
                                        if s_cur != blanco:
                                            add_tr(f"{q_exp_r}_push_{s_carry}", s_cur, f"{q_exp_r}_push_{s_cur}", s_carry, "R")
                                    add_tr(f"{q_exp_r}_push_{s_carry}", blanco, siguiente_fase, s_carry, "L")

    return EspecificacionMT(
        nombre=f"{spec.nombre} (Reducida {k}→1 cinta)",
        tipo_origen=f"MT {k} Cintas → Reducción a 1 Cinta",
        estados=estados_1,
        alfabeto_cinta=alfabeto_1,
        simbolo_blanco=blanco,
        estado_inicial="q_init_0",
        estados_finales=finales_1,
        transiciones=trans_1,
        notas=[f"Reducción constructiva desde {k} cintas con delimitador '#' y marcas '*'."],
    )


# ==============================================================================
# EJEMPLO INTEGRADO DE DOBLE CINTA (2 CINTAS): RECONOCEDOR DE { w#w | w ∈ {a,b}* }
# ==============================================================================
def ejemplo_mt_doble_cinta() -> Tuple[EspecificacionMTMulticinta, List[str]]:
    texto = """
cintas: 2
estados: q0, q1, qf
inicial: q0
finales: qf
transiciones:
q0 | a, □ -> q0 | a, a | R, R
q0 | b, □ -> q0 | b, b | R, R
q0 | #, □ -> q1 | #, □ | R, L
q1 | a, a -> q1 | a, a | R, L
q1 | b, b -> q1 | b, b | R, L
q1 | □, □ -> qf | □, □ | S, S
"""
    spec = parsear_mt_texto(texto, nombre="Ejemplo Doble Cinta: L = { w#w }")
    return spec, ["ab#ab", ""]