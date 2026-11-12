import pytest

from language.errors import InstinctRuntimeError, Location
from language.context import EvalContext
from language.parser import parse_text
from language.ast import Literal, Variable, UnaryOp, BinaryOp, FunctionCall

L = Location(1, 1)


class FakeContext(EvalContext):
    def __init__(self, variables=None, functions=None):
        self.variables = variables or {}
        self.functions = functions or {}
        self.calls = []

    def get_variable(self, name, location):
        if name not in self.variables:
            raise InstinctRuntimeError(location, f"variable {name!r} used before assignment")
        return self.variables[name]

    def call_function(self, name, args, location):
        self.calls.append((name, args))
        return self.functions[name]


class Boom:
    """Nodo que explota si se evalúa (para probar el cortocircuito)."""
    location = L

    def evaluate(self, ctx):
        raise AssertionError("no deberia evaluarse")


def ev(node, ctx=None):
    return node.evaluate(ctx or FakeContext())


def test_literal_se_evalua_a_si_mismo():
    assert ev(Literal(42, L)) == 42
    assert ev(Literal("grass", L)) == "grass"


def test_variable_devuelve_su_valor():
    assert ev(Variable("health", L), FakeContext(variables={"health": 80})) == 80


def test_variable_no_definida_es_error():
    with pytest.raises(InstinctRuntimeError):
        ev(Variable("nope", L))


def test_aritmetica_y_division_entera():
    assert ev(BinaryOp("+", Literal(2, L), Literal(3, L), L)) == 5
    assert ev(BinaryOp("/", Literal(7, L), Literal(2, L), L)) == 3
    assert ev(BinaryOp("%", Literal(7, L), Literal(3, L), L)) == 1


def test_division_por_cero_es_error():
    with pytest.raises(InstinctRuntimeError):
        ev(BinaryOp("/", Literal(1, L), Literal(0, L), L))


def test_comparaciones_dan_1_0():
    assert ev(BinaryOp("<", Literal(1, L), Literal(2, L), L)) == 1
    assert ev(BinaryOp(">", Literal(1, L), Literal(2, L), L)) == 0


def test_orden_sobre_texto_es_error():
    with pytest.raises(InstinctRuntimeError):
        ev(BinaryOp("<", Literal("a", L), Literal("b", L), L))


def test_igualdad_mezcla_tipos_es_error():
    with pytest.raises(InstinctRuntimeError):
        ev(BinaryOp("==", Literal(3, L), Literal("3", L), L))


def test_menos_unario():
    assert ev(UnaryOp("-", Literal(7, L), L)) == -7
    with pytest.raises(InstinctRuntimeError):
        ev(UnaryOp("-", Literal("x", L), L))


def test_logicos_devuelven_0_1():
    assert ev(BinaryOp("and", Literal(5, L), Literal(3, L), L)) == 1
    assert ev(BinaryOp("and", Literal(0, L), Literal(3, L), L)) == 0
    assert ev(BinaryOp("or", Literal(0, L), Literal("", L), L)) == 0
    assert ev(UnaryOp("not", Literal(0, L), L)) == 1
    assert ev(UnaryOp("not", Literal("x", L), L)) == 0


def test_cortocircuito_and_no_evalua_la_derecha():
    assert BinaryOp("and", Literal(0, L), Boom(), L).evaluate(FakeContext()) == 0


def test_cortocircuito_or_no_evalua_la_derecha():
    assert BinaryOp("or", Literal(1, L), Boom(), L).evaluate(FakeContext()) == 1


def test_function_call_pasa_args_ya_evaluados():
    ctx = FakeContext(functions={"see": 2})
    node = FunctionCall("see", [Literal(1, L), Literal(2, L)], L)
    assert node.evaluate(ctx) == 2
    assert ctx.calls == [("see", [1, 2])]


def test_integracion_con_el_parser():
    header, instrs = parse_text(
        "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\nstart:\n"
        "x = 2 + 3 * 4\n"
    )
    assert instrs[0].value.evaluate(FakeContext()) == 14
