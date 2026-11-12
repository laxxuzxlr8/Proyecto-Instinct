"""Interfaz que un nodo de expresión necesita del exterior para evaluarse.

El runtime/mundo la implementará; en los tests se usa un FakeContext. Mantiene
a language/ desacoplado de world/ (inyección de dependencias).
"""
from abc import ABC, abstractmethod

from language.errors import Location


class EvalContext(ABC):
    @abstractmethod
    def get_variable(self, name: str, location: Location):
        """Valor de una variable propia, percepción o constante.
        Lanza InstinctRuntimeError si la variable no está definida."""

    @abstractmethod
    def call_function(self, name: str, args: list, location: Location):
        """Resultado de una función reservada (see, name) con los argumentos
        ya evaluados."""


class ExecContext(EvalContext):
    """Lo que una instrucción necesita del exterior para ejecutarse: además de
    evaluar expresiones (heredado), guardar variables y aplicar acciones."""

    @abstractmethod
    def set_variable(self, name: str, value, location: Location):
        """Guarda el valor de una variable propia de la criatura."""

    @abstractmethod
    def perform_action(self, name: str, args: list, location: Location) -> bool:
        """Aplica una acción al mundo con los argumentos ya evaluados.
        Devuelve True si consumió el turno (todas menos say)."""
