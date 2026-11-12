"""Señales de control de flujo que devuelve cada instrucción al ejecutarse.

El motor de turnos las interpreta: Continue pasa a la siguiente instrucción,
Jump salta a una etiqueta, EndTurn indica que una acción consumió el turno.
Así las instrucciones no tocan el puntero directamente.
"""


class Continue:
    """Pasar a la siguiente instrucción."""


class Jump:
    """Saltar a una etiqueta (por su nombre)."""

    def __init__(self, label):
        self.label = label


class EndTurn:
    """Una acción consumió el turno: detener la ejecución."""


# Continue y EndTurn no llevan datos: una sola instancia reutilizable de cada uno.
CONTINUE = Continue()
END_TURN = EndTurn()
