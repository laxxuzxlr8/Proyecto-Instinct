from app.inspector import describe_expr, describe_instruction
from language.ast import (Literal, Variable, UnaryOp, BinaryOp, FunctionCall)
from language.errors import Location
from language.compiler import compile_creature

LOC = Location(1, 1)


def test_describe_expr_casos():
    assert describe_expr(Literal(3, LOC)) == "3"
    assert describe_expr(Literal("hola", LOC)) == '"hola"'
    assert describe_expr(Variable("x", LOC)) == "x"
    assert describe_expr(UnaryOp("not", Variable("x", LOC), LOC)) == "not x"
    assert describe_expr(UnaryOp("-", Literal(3, LOC), LOC)) == "-3"
    assert describe_expr(BinaryOp("+", Literal(1, LOC), Literal(2, LOC), LOC)) == "1 + 2"
    assert describe_expr(FunctionCall("see", [Literal(1, LOC), Literal(0, LOC)], LOC)) == "see(1, 0)"


def test_describe_instruction_casos():
    prog = compile_creature(
        "creature T\nfaction f\nhealth 10\nvision 3\nlifespan 100\n"
        "start:\ncont = 1 + 2\nif cont goto done\nmove(1, 0, 1)\ndone:\ngoto start\n").program
    textos = [describe_instruction(i) for i in prog.instructions]
    # 'start' es etiqueta implícita (no es nodo); 'done:' sí es un nodo Label
    assert textos == ["cont = 1 + 2", "if cont goto done", "move(1, 0, 1)", "done:", "goto start"]
