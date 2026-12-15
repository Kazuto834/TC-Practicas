import pytest
from codificacion_mtu import (
    ErrorCodificacionMTU,
    cargar_jff_para_mtu,
    desde_expresion_regular,
    desde_lenguaje_o_operacion_p1,
    ejemplo_oficial_pdf,
    transcribir_a_mtu,
)


def test_ejemplo_oficial_pdf():
    spec, w = ejemplo_oficial_pdf()
    resultado = transcribir_a_mtu(spec, cadena_w=w)

    assert resultado.mapa_estados == {"q5": "1", "q2": "11"}
    assert resultado.mapa_simbolos == {"□": "1", "a": "11", "b": "111"}
    assert resultado.bloque_w == "110111"
    assert resultado.bloque_finales == "F11"
    assert (
        resultado.cadena_mtu
        == "110111D1011010111011D1011101011101D10101101011F11"
    )


def test_cadena_vacia_epsilon():
    spec, _ = ejemplo_oficial_pdf()
    resultado = transcribir_a_mtu(spec, cadena_w="")
    assert resultado.bloque_w == ""
    assert resultado.cadena_mtu.startswith("D1011010111011")


def test_jff_turing_xml():
    xml_turing = """<?xml version="1.0" encoding="UTF-8"?>
    <structure>
        <type>turing</type>
        <automaton>
            <state id="0" name="q0"><initial/></state>
            <state id="1" name="q1"><final/></state>
            <transition>
                <from>0</from><to>0</to><read>0</read><write>1</write><move>R</move>
            </transition>
            <transition>
                <from>0</from><to>1</to><read/><write/><move>R</move>
            </transition>
        </automaton>
    </structure>
    """
    spec = cargar_jff_para_mtu(xml_turing)
    res = transcribir_a_mtu(spec, cadena_w="00")
    assert res.bloque_w == "11011"
    assert res.bloque_finales == "F11"
    assert "D1011010111011" in res.bloque_transiciones


def test_expresion_regular_a_mtu():
    spec = desde_expresion_regular("(a+b)*abb")
    res = transcribir_a_mtu(spec, cadena_w="aabb")
    assert res.cadena_mtu.endswith(res.bloque_finales)
    assert "D" in res.bloque_transiciones


def test_lenguajes_practica1_a_mtu():
    spec_l, _ = desde_lenguaje_o_operacion_p1("lenguaje_finito", "a, ab, abb")
    res_l = transcribir_a_mtu(spec_l, cadena_w="ab")
    assert res_l.cadena_mtu.endswith(res_l.bloque_finales)

    spec_k, _ = desde_lenguaje_o_operacion_p1("kleene", "0, 1")
    res_k = transcribir_a_mtu(spec_k, cadena_w="010")
    assert res_k.bloque_finales == "F1"


def test_movimiento_stay_invalido():
    xml_stay = """<?xml version="1.0" encoding="UTF-8"?>
    <structure>
        <type>turing</type>
        <automaton>
            <state id="0" name="q0"><initial/></state>
            <transition>
                <from>0</from><to>0</to><read>a</read><write>a</write><move>S</move>
            </transition>
        </automaton>
    </structure>
    """
    with pytest.raises(ErrorCodificacionMTU):
        cargar_jff_para_mtu(xml_stay)