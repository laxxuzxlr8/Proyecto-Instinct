"""Registro central del catálogo: nombre -> instancia de la definición.

El checker consulta aquí para validar que una acción o función existe y con
cuántos argumentos. Extender el lenguaje es registrar una clase más.
"""
from catalog.actions import BASE_ACTIONS
from catalog.functions import BASE_FUNCTIONS

ACTIONS = {cls.name: cls() for cls in BASE_ACTIONS}
FUNCTIONS = {cls.name: cls() for cls in BASE_FUNCTIONS}
