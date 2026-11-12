"""Árbol de Sintaxis Abstracta (AST) de Instinct.

El AST representa un programa como objetos. Hay dos familias de nodos:
expresiones (producen un valor) e instrucciones (hacen algo). El parser
construye estos nodos; el intérprete los recorrerá.
"""
from dataclasses import dataclass

from language.errors import Location
from language.operators import apply_binary, apply_unary, is_truthy


# --------------------------- Expresiones ---------------------------
class Expression:
    """Nodo que produce un valor al evaluarse."""


@dataclass
class Literal(Expression):
    value: object        # int o str (el tipo se fija al parsear)
    location: Location

    def evaluate(self, ctx):
        return self.value


@dataclass
class Variable(Expression):
    name: str
    location: Location

    def evaluate(self, ctx):
        return ctx.get_variable(self.name, self.location)


@dataclass
class UnaryOp(Expression):
    op: str              # "-" o "not"
    operand: Expression
    location: Location

    def evaluate(self, ctx):
        return apply_unary(self.op, self.operand.evaluate(ctx), self.location)


@dataclass
class BinaryOp(Expression):
    op: str              # aritmético, de comparación o lógico
    left: Expression
    right: Expression
    location: Location

    def evaluate(self, ctx):
        # and/or con cortocircuito: deciden si evaluar la parte derecha
        if self.op == "and":
            if not is_truthy(self.left.evaluate(ctx)):
                return 0
            return 1 if is_truthy(self.right.evaluate(ctx)) else 0
        if self.op == "or":
            if is_truthy(self.left.evaluate(ctx)):
                return 1
            return 1 if is_truthy(self.right.evaluate(ctx)) else 0
        return apply_binary(self.op, self.left.evaluate(ctx), self.right.evaluate(ctx), self.location)


@dataclass
class FunctionCall(Expression):
    name: str
    args: list           # list[Expression]
    location: Location

    def evaluate(self, ctx):
        args = [arg.evaluate(ctx) for arg in self.args]
        return ctx.call_function(self.name, args, self.location)


# --------------------------- Instrucciones ---------------------------
class Instruction:
    """Nodo que hace algo al ejecutarse. Una por línea del cuerpo."""


@dataclass
class Label(Instruction):
    name: str
    location: Location


@dataclass
class Assignment(Instruction):
    target: str
    value: Expression
    location: Location


@dataclass
class Goto(Instruction):
    label: str
    location: Location


@dataclass
class ConditionalGoto(Instruction):
    condition: Expression
    label: str
    location: Location


@dataclass
class ActionCall(Instruction):
    name: str
    args: list           # list[Expression]
    location: Location


# --------------------------- Contenedores ---------------------------
@dataclass
class Program:
    instructions: list   # list[Instruction], el cuerpo aplanado en orden
    labels: dict         # nombre de etiqueta -> índice en instructions


@dataclass
class CreatureSpecies:
    name: str
    faction: str
    health: int
    vision: int
    lifespan: int
    program: Program
