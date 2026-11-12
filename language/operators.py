"""Reglas de tipos de las expresiones de Instinct.

Funciones puras: aplican un operador a valores ya evaluados y validan los
tipos. Lanzan InstinctRuntimeError si se viola una regla. Los lógicos
(and/or) no están aquí: se resuelven en BinaryOp.evaluate por el cortocircuito.
"""
from language.errors import InstinctRuntimeError

ARITHMETIC_OPS = {"+", "-", "*", "/", "%"}
ORDER_OPS = {"<", "<=", ">", ">="}
EQUALITY_OPS = {"==", "!="}


def is_truthy(value) -> bool:
    """Falso: el entero 0 y el texto vacío "". Verdadero: todo lo demás."""
    return not (value == 0 or value == "")


def apply_unary(op: str, value, location) -> int:
    if op == "not":
        return 0 if is_truthy(value) else 1
    if op == "-":
        _require_int(value, location, "unary minus")
        return -value
    raise InstinctRuntimeError(location, f"unknown unary operator {op!r}")


def apply_binary(op: str, left, right, location):
    if op in ARITHMETIC_OPS:
        return _apply_arithmetic(op, left, right, location)
    if op in ORDER_OPS:
        _require_int(left, location, "order comparison")
        _require_int(right, location, "order comparison")
        return _bool_to_int(_compare_order(op, left, right))
    if op in EQUALITY_OPS:
        if type(left) is not type(right):
            raise InstinctRuntimeError(location, "cannot compare int and text")
        result = (left == right) if op == "==" else (left != right)
        return _bool_to_int(result)
    raise InstinctRuntimeError(location, f"unknown binary operator {op!r}")


def _apply_arithmetic(op, left, right, location):
    _require_int(left, location, "arithmetic")
    _require_int(right, location, "arithmetic")
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        if right == 0:
            raise InstinctRuntimeError(location, "division by zero")
        return left // right      # división entera estilo Python
    # op == "%"
    if right == 0:
        raise InstinctRuntimeError(location, "modulo by zero")
    return left % right


def _compare_order(op, left, right):
    if op == "<":
        return left < right
    if op == "<=":
        return left <= right
    if op == ">":
        return left > right
    return left >= right      # ">="


def _require_int(value, location, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise InstinctRuntimeError(location, f"{what} needs integers, got {type(value).__name__}")


def _bool_to_int(value) -> int:
    return 1 if value else 0
