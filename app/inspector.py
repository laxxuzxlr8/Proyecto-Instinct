"""Inspector: construye las líneas a mostrar de lo seleccionado (criatura, objeto
o terreno) y renderiza en texto legible las instrucciones/expresiones del programa
Instinct. Es lógica pura (sin pygame): devuelve órdenes que el renderer pinta.

El renderizador del AST vive aquí (en app/) para NO tocar language/: es una vista
de depuración, no parte del lenguaje.
"""
from language.ast import (Literal, Variable, UnaryOp, BinaryOp, FunctionCall,
                          Label, Assignment, Goto, ConditionalGoto, ActionCall)
from app import theme


def describe_expr(expr):
    """Texto legible de una expresión del AST (para la vista del inspector)."""
    if isinstance(expr, Literal):
        return f'"{expr.value}"' if isinstance(expr.value, str) else str(expr.value)
    if isinstance(expr, Variable):
        return expr.name
    if isinstance(expr, UnaryOp):
        sep = " " if expr.op == "not" else ""
        return f"{expr.op}{sep}{describe_expr(expr.operand)}"
    if isinstance(expr, BinaryOp):
        return f"{describe_expr(expr.left)} {expr.op} {describe_expr(expr.right)}"
    if isinstance(expr, FunctionCall):
        return f"{expr.name}({', '.join(describe_expr(a) for a in expr.args)})"
    return "?"


def describe_instruction(instr):
    """Texto legible de una instrucción del AST (para la vista del inspector)."""
    if isinstance(instr, Label):
        return f"{instr.name}:"
    if isinstance(instr, Assignment):
        return f"{instr.target} = {describe_expr(instr.value)}"
    if isinstance(instr, Goto):
        return f"goto {instr.label}"
    if isinstance(instr, ConditionalGoto):
        return f"if {describe_expr(instr.condition)} goto {instr.label}"
    if isinstance(instr, ActionCall):
        return f"{instr.name}({', '.join(describe_expr(a) for a in instr.args)})"
    return "?"


MAX_VARS = 6


def inspect_lines(target, world):
    """Órdenes de dibujo del inspector para el objetivo dado:
    ("header", texto, color) / ("line", texto) / ("sep", texto).
    target es ("creature", c) o ("tile", x, y)."""
    kind = target[0]
    if kind == "creature":
        return _creature_lines(target[1])
    x, y = target[1], target[2]
    occ = world.grid.occupant_at(x, y)
    if occ is not None and occ not in world.creatures:
        return _object_lines(occ, x, y)
    return _terrain_lines(world.grid.terrain_at(x, y), x, y)


def _creature_lines(c):
    lines = [("header", f"{c.name}  [{c.faction}]", theme.faction_color(c.faction)),
             ("line", f"Vida: {c.health}/{c.species.health}"),
             ("line", f"Edad {c.age} / {c.lifespan}"),
             ("line", f"Vision {c.vision}   Oido {c.hearing}")]
    if c.species.ammo > 0 or c.ammo > 0:
        lines.append(("line", f"Municion {c.ammo}"))
    lines.append(("line", f"Infeccion: {_infection_text(c)}"))
    lines.append(("line", f"Pos ({c.x}, {c.y})"))
    lines.append(("sep", "ultima accion"))
    lines.append(("line", _last_action_line(c)))
    lines.append(("sep", "memoria"))
    items = list(c.variables.items())
    for name, value in items[:MAX_VARS]:
        lines.append(("line", f"{name} = {value}"))
    if len(items) > MAX_VARS:
        lines.append(("line", f"...+{len(items) - MAX_VARS} mas"))
    return lines


def _infection_text(c):
    if c.bite_timer > 0 and c.pending_species is not None:
        return f"incubando {c.bite_timer} -> {c.pending_species.name}"
    return "infectado" if c.infected else "sano"


def _last_action_line(c):
    """La última acción que consumió turno (lo que de verdad hizo). El pc apunta a
    la instrucción siguiente, por eso no sirve para esto."""
    if c.last_action is None:
        return "(aun no actua)"
    instr = c.last_action
    return f"L{instr.location.line}: {instr.name}"      # solo el nombre de la accion, sin argumentos


def _object_lines(occ, x, y):
    lines = [("header", occ.name, theme.object_color(occ.name))]
    maximo = getattr(occ, "resource_max", None)
    lines.append(("line", f"Reserva: {occ.reserve}" + (f"/{maximo}" if maximo is not None else "")))
    if getattr(occ, "owner", None):
        lines.append(("line", f"Dueno: {occ.owner}"))
    if hasattr(occ, "spread_radius"):
        lines.append(("line", f"Radio esporas {occ.spread_radius}"))
    if hasattr(occ, "raise_timer"):
        lines.append(("line", f"reanima en {occ.raise_timer} -> {occ.species_to_raise.name}"))
    if hasattr(occ, "faction") and occ.name == "Trap":
        lines.append(("line", f"Faccion: {occ.faction}"))
    lines.append(("line", f"Pos ({x}, {y})"))
    return lines


def _terrain_lines(terrain, x, y):
    lines = [("header", terrain.name, theme.terrain_color(terrain.name)),
             ("line", f"Recurso: {terrain.reserve}/{terrain.resource_max}"),
             ("line", f"Pisable: {'si' if terrain.walkable else 'no'}"),
             ("line", f"Oculta: {'si' if terrain.conceals else 'no'}")]
    if terrain.spores is not None:
        lines.append(("line", f"Esporas {terrain.spores.density}"))
    if terrain.is_sheltered:
        lines.append(("line", "Refugio: si"))
    lines.append(("line", f"Pos ({x}, {y})"))
    return lines
