"""Árbol de Sintaxis Abstracta (AST) de Instinct.

El AST representa un programa como objetos. Hay dos familias de nodos:
expresiones (producen un valor) e instrucciones (hacen algo). El parser
construye estos nodos; el intérprete los recorrerá.
"""
from dataclasses import dataclass

from language.errors import Location


# --------------------------- Expresiones ---------------------------
class Expression:
    """Nodo que produce un valor al evaluarse."""


@dataclass
class Literal(Expression):
    value: object        # int o str (el tipo se fija al parsear)
    location: Location


@dataclass
class Variable(Expression):
    name: str
    location: Location


@dataclass
class UnaryOp(Expression):
    op: str              # "-" o "not"
    operand: Expression
    location: Location


@dataclass
class BinaryOp(Expression):
    op: str              # aritmético, de comparación o lógico
    left: Expression
    right: Expression
    location: Location


@dataclass
class FunctionCall(Expression):
    name: str
    args: list           # list[Expression]
    location: Location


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
