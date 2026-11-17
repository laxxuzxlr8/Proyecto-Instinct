"""Validación semántica estática: recorre el AST sin ejecutar nada.

Comprueba la cabecera, las etiquetas, la aridad de acciones/funciones y las
asignaciones a nombres de solo lectura. Si todo cuadra, construye la
CreatureSpecies.
"""
from language.errors import SemanticError, Location
from language.ast import (
    Literal, Variable, UnaryOp, BinaryOp, FunctionCall,
    Label, Assignment, Goto, ConditionalGoto, ActionCall,
    Program, CreatureSpecies,
)
from catalog import registry
from catalog.names import READONLY_NAMES

REQUIRED_KEYS = ["creature", "faction", "health", "vision", "lifespan"]


def check(header: dict, instructions: list) -> CreatureSpecies:
    _check_header_presence(header)
    name = header["creature"].value
    faction = header["faction"].value
    health = _positive_int(header["health"], "health")
    vision = _positive_int(header["vision"], "vision")
    lifespan = _positive_int(header["lifespan"], "lifespan")
    hearing = _positive_int(header["hearing"], "hearing") if "hearing" in header else vision
    infected = _flag(header["infected"], "infected") if "infected" in header else 0
    ammo = _nonneg_int(header["ammo"], "ammo") if "ammo" in header else 0

    labels = _build_labels(instructions)
    for instr in instructions:
        _check_instruction(instr, labels)

    return CreatureSpecies(name, faction, health, vision, lifespan,
                           Program(instructions, labels), hearing=hearing,
                           infected=infected, ammo=ammo)


def _check_header_presence(header: dict):
    for key in REQUIRED_KEYS:
        if key not in header:
            raise SemanticError(Location(1, 1), f"missing required header key {key!r}")


def _positive_int(token, key: str) -> int:
    value = int(token.value)
    if value < 1:
        raise SemanticError(token.location, f"{key} must be >= 1, got {value}")
    return value


def _flag(token, key: str) -> int:
    value = int(token.value)
    if value not in (0, 1):
        raise SemanticError(token.location, f"{key} must be 0 or 1, got {value}")
    return value


def _nonneg_int(token, key: str) -> int:
    # como _positive_int pero admite 0: una criatura puede nacer sin municion
    value = int(token.value)
    if value < 0:
        raise SemanticError(token.location, f"{key} must be >= 0, got {value}")
    return value


def _build_labels(instructions: list) -> dict:
    # 'start' es la etiqueta implícita del inicio del cuerpo: apunta a la
    # primera instrucción (índice 0), que es a donde salta 'goto start'.
    labels = {"start": 0}
    for index, instr in enumerate(instructions):
        if isinstance(instr, Label):
            if instr.name in labels:
                raise SemanticError(instr.location, f"duplicate label {instr.name!r}")
            labels[instr.name] = index
    return labels


def _check_instruction(instr, labels: dict):
    if isinstance(instr, Label):
        return
    if isinstance(instr, Goto):
        _check_label_exists(instr.label, labels, instr.location)
    elif isinstance(instr, ConditionalGoto):
        _check_label_exists(instr.label, labels, instr.location)
        _check_expression(instr.condition)
    elif isinstance(instr, Assignment):
        if instr.target in READONLY_NAMES:
            raise SemanticError(instr.location, f"cannot assign to read-only name {instr.target!r}")
        _check_expression(instr.value)
    elif isinstance(instr, ActionCall):
        action = registry.ACTIONS.get(instr.name)
        if action is None:
            raise SemanticError(instr.location, f"unknown action {instr.name!r}")
        if len(instr.args) != action.arity:
            raise SemanticError(
                instr.location,
                f"action {instr.name!r} expects {action.arity} args, got {len(instr.args)}",
            )
        for arg in instr.args:
            _check_expression(arg)


def _check_label_exists(name: str, labels: dict, location):
    if name not in labels:
        raise SemanticError(location, f"goto to unknown label {name!r}")


def _check_expression(expr):
    if isinstance(expr, (Literal, Variable)):
        return
    if isinstance(expr, UnaryOp):
        _check_expression(expr.operand)
    elif isinstance(expr, BinaryOp):
        _check_expression(expr.left)
        _check_expression(expr.right)
    elif isinstance(expr, FunctionCall):
        func = registry.FUNCTIONS.get(expr.name)
        if func is None:
            raise SemanticError(expr.location, f"unknown function {expr.name!r}")
        if len(expr.args) != func.arity:
            raise SemanticError(
                expr.location,
                f"function {expr.name!r} expects {func.arity} args, got {len(expr.args)}",
            )
        for arg in expr.args:
            _check_expression(arg)
