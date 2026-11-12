import pytest

from language.errors import InstinctRuntimeError, Location
from language.operators import apply_binary, apply_unary, is_truthy

L = Location(1, 1)


def test_is_truthy():
    assert is_truthy(0) is False
    assert is_truthy("") is False
    assert is_truthy(5) is True
    assert is_truthy(-1) is True
    assert is_truthy("x") is True


def test_aritmetica_exige_enteros():
    assert apply_binary("+", 2, 3, L) == 5
    assert apply_binary("-", 2, 3, L) == -1
    assert apply_binary("*", 2, 3, L) == 6
    with pytest.raises(InstinctRuntimeError):
        apply_binary("+", 2, "x", L)


def test_division_es_entera():
    assert apply_binary("/", 7, 2, L) == 3
    assert apply_binary("/", -7, 2, L) == -4   # // redondea hacia abajo
    with pytest.raises(InstinctRuntimeError):
        apply_binary("/", 1, 0, L)


def test_modulo():
    assert apply_binary("%", 7, 3, L) == 1
    with pytest.raises(InstinctRuntimeError):
        apply_binary("%", 1, 0, L)


def test_comparaciones_de_orden():
    assert apply_binary("<", 1, 2, L) == 1
    assert apply_binary(">=", 2, 2, L) == 1
    assert apply_binary(">", 1, 2, L) == 0
    with pytest.raises(InstinctRuntimeError):
        apply_binary("<", "a", "b", L)


def test_igualdad_mismo_tipo():
    assert apply_binary("==", 3, 3, L) == 1
    assert apply_binary("!=", 3, 4, L) == 1
    assert apply_binary("==", "a", "a", L) == 1
    assert apply_binary("!=", "a", "b", L) == 1


def test_igualdad_mezcla_tipos_es_error():
    with pytest.raises(InstinctRuntimeError):
        apply_binary("==", 3, "3", L)


def test_unario():
    assert apply_unary("-", 5, L) == -5
    assert apply_unary("not", 0, L) == 1
    assert apply_unary("not", 5, L) == 0
    with pytest.raises(InstinctRuntimeError):
        apply_unary("-", "x", L)
