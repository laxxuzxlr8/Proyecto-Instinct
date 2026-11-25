"""Inspector: construye las líneas a mostrar de lo seleccionado (criatura, objeto
o terreno) y renderiza en texto legible las instrucciones/expresiones del programa
Instinct. Es lógica pura (sin pygame): devuelve órdenes que el renderer pinta.

El renderizador del AST vive aquí (en app/) para NO tocar language/: es una vista
de depuración, no parte del lenguaje.
"""
from language.ast import (Literal, Variable, UnaryOp, BinaryOp, FunctionCall,
                          Label, Assignment, Goto, ConditionalGoto, ActionCall)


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
