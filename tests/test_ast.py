from language.errors import Location
from language.ast import (
    Expression, Instruction,
    Literal, Variable, UnaryOp, BinaryOp, FunctionCall,
    Label, Assignment, Goto, ConditionalGoto, ActionCall,
    Program, CreatureSpecies,
)

L = Location(1, 1)


def test_las_expresiones_heredan_de_expression():
    for node in [
        Literal(1, L), Variable("x", L), UnaryOp("-", Literal(1, L), L),
        BinaryOp("+", Literal(1, L), Literal(2, L), L),
        FunctionCall("see", [Literal(0, L), Literal(0, L)], L),
    ]:
        assert isinstance(node, Expression)


def test_las_instrucciones_heredan_de_instruction():
    for node in [
        Label("start", L), Assignment("x", Literal(1, L), L),
        Goto("start", L), ConditionalGoto(Variable("health", L), "flee", L),
        ActionCall("wait", [Literal(1, L)], L),
    ]:
        assert isinstance(node, Instruction)


def test_binaryop_guarda_operador_y_operandos():
    node = BinaryOp("<", Variable("health", L), Literal(20, L), L)
    assert node.op == "<"
    assert isinstance(node.left, Variable)
    assert isinstance(node.right, Literal)


def test_program_y_creature_species():
    prog = Program(instructions=[Label("start", L)], labels={"start": 0})
    sp = CreatureSpecies("Uruk", "isengard", 80, 6, 400, prog)
    assert sp.name == "Uruk"
    assert sp.program.labels["start"] == 0


def test_species_hearing_defaults_to_vision():
    prog = Program([], {"start": 0})
    sp = CreatureSpecies("Uruk", "isengard", 80, 6, 400, prog)
    assert sp.hearing == 6


def test_species_hearing_explicit():
    prog = Program([], {"start": 0})
    sp = CreatureSpecies("Clicker", "cordyceps", 90, 1, 400, prog, hearing=8)
    assert sp.hearing == 8
