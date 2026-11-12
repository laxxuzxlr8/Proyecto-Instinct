from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    """Posición (línea, columna) en el código fuente, base 1."""
    line: int
    column: int

    def __str__(self) -> str:
        return f"line {self.line}, col {self.column}"


class InstinctError(Exception):
    """Raíz de todos los errores del lenguaje Instinct."""


class CompileError(InstinctError):
    """Error detectable SIN simular: léxico, sintáctico o semántico."""

    def __init__(self, location: Location, message: str):
        self.location = location
        self.message = message
        super().__init__(f"{message} ({location})")


class LexicalError(CompileError):
    """Carácter desconocido, string sin cerrar, número inválido."""


class InstinctSyntaxError(CompileError):
    """Línea mal formada o expresión inválida."""


class SemanticError(CompileError):
    """Etiqueta inexistente/duplicada, cabecera incompleta, aridad, etc."""


class InstinctRuntimeError(InstinctError):
    """Error producido al ejecutar una criatura: división por cero, variable
    leída antes de asignarse, dx/dy fuera de rango o mezcla de tipos."""

    def __init__(self, location: Location, message: str):
        self.location = location
        self.message = message
        super().__init__(f"{message} ({location})")
