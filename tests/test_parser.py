import pytest

from language.errors import InstinctSyntaxError
from language.parser import parse_text
from language.ast import (
    UnaryOp, BinaryOp, FunctionCall,
    Label, Assignment, Goto, ConditionalGoto, ActionCall,
)

HEADER = "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\nstart:\n"


def body(lines):
    return parse_text(HEADER + lines)[1]


def test_cabecera_se_lee_en_dict():
    header, _ = parse_text(HEADER)
    assert header["creature"].value == "X"
    assert header["health"].value == "1"


def test_goto_y_label():
    instrs = body("flee:\ngoto flee\n")
    assert isinstance(instrs[0], Label) and instrs[0].name == "flee"
    assert isinstance(instrs[1], Goto) and instrs[1].label == "flee"


def test_if_goto():
    instrs = body("if health < 20 goto flee\n")
    cg = instrs[0]
    assert isinstance(cg, ConditionalGoto)
    assert cg.label == "flee"
    assert isinstance(cg.condition, BinaryOp) and cg.condition.op == "<"


def test_assignment():
    instrs = body("x = 1 + 2\n")
    a = instrs[0]
    assert isinstance(a, Assignment) and a.target == "x"
    assert isinstance(a.value, BinaryOp) and a.value.op == "+"


def test_action_con_argumentos():
    instrs = body("move(enemy_dx, enemy_dy, 2)\n")
    act = instrs[0]
    assert isinstance(act, ActionCall) and act.name == "move"
    assert len(act.args) == 3


def test_llamada_a_funcion_en_expresion():
    instrs = body("if see(x, y) == 0 goto a\na:\n")
    cond = instrs[0].condition
    assert isinstance(cond.left, FunctionCall) and cond.left.name == "see"
    assert len(cond.left.args) == 2


def test_menos_unario():
    instrs = body("move(-enemy_dx, -enemy_dy, 3)\n")
    arg0 = instrs[0].args[0]
    assert isinstance(arg0, UnaryOp) and arg0.op == "-"


def test_precedencia_mul_sobre_suma():
    # 1 + 2 * 3  ->  1 + (2 * 3)
    instrs = body("x = 1 + 2 * 3\n")
    top = instrs[0].value
    assert top.op == "+"
    assert isinstance(top.right, BinaryOp) and top.right.op == "*"


def test_precedencia_and_sobre_or():
    # a or b and c  ->  a or (b and c)
    instrs = body("if a or b and c goto a\na:\n")
    cond = instrs[0].condition
    assert cond.op == "or"
    assert isinstance(cond.right, BinaryOp) and cond.right.op == "and"


def test_not_tiene_precedencia_alta():
    # not a < b  ->  (not a) < b   (según la tabla del spec)
    instrs = body("if not a < b goto a\na:\n")
    cond = instrs[0].condition
    assert cond.op == "<"
    assert isinstance(cond.left, UnaryOp) and cond.left.op == "not"


def test_parentesis():
    instrs = body("x = (1 + 2) * 3\n")
    top = instrs[0].value
    assert top.op == "*"
    assert isinstance(top.left, BinaryOp) and top.left.op == "+"


def test_dos_cosas_en_una_linea_es_error():
    with pytest.raises(InstinctSyntaxError):
        body("move(0, 0, 1) goto x\n")


def test_expresion_mal_formada_es_error():
    with pytest.raises(InstinctSyntaxError):
        body("x = 1 +\n")


def test_archivo_que_no_empieza_por_creature_es_error():
    with pytest.raises(InstinctSyntaxError):
        parse_text("faction f\ncreature X\nstart:\n")


def test_comentarios_y_lineas_en_blanco_se_ignoran():
    instrs = body("# hola\n\ngoto a\n\na:\n")
    assert isinstance(instrs[0], Goto)


def test_header_accepts_hearing_key():
    code = (
        "creature Clicker\nfaction cordyceps\nhealth 90\nvision 1\n"
        "hearing 8\nlifespan 400\nstart:\n    wait(1)\n"
    )
    header, _ = parse_text(code)
    assert header["hearing"].value == "8"


def test_header_rejects_unknown_key():
    code = (
        "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\n"
        "smell 3\nstart:\n    wait(1)\n"
    )
    with pytest.raises(InstinctSyntaxError):
        parse_text(code)
