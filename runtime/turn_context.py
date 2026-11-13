"""El puente entre una criatura y el mundo durante su turno.

Implementa el contrato ExecContext que el intérprete necesita: leer/guardar
variables, resolver percepciones y constantes, y aplicar acciones y funciones.
Se crea uno por turno (TurnContext(creature, world)); así no hay 'criatura
activa' mutable que mantener. Es la versión real del FakeExecContext de los
tests del intérprete.
"""
from language.context import ExecContext
from language.errors import InstinctRuntimeError
from catalog.names import CONSTANT_VALUES
from catalog.registry import ACTIONS, FUNCTIONS
from runtime.perceptions import PERCEPTIONS_TABLE


class TurnContext(ExecContext):
    def __init__(self, creature, world):
        self.creature = creature
        self.world = world

    def get_variable(self, name, location):
        if name in CONSTANT_VALUES:
            return CONSTANT_VALUES[name]
        resolver = PERCEPTIONS_TABLE.get(name)
        if resolver is not None:
            return resolver(self.creature, self.world)
        if name in self.creature.variables:
            return self.creature.variables[name]
        raise InstinctRuntimeError(location, f"variable {name!r} leída antes de asignarse")

    def set_variable(self, name, value, location):
        self.creature.variables[name] = value

    def perform_action(self, name, args, location):
        return ACTIONS[name].apply(self.creature, self.world, args, location)

    def call_function(self, name, args, location):
        return FUNCTIONS[name].evaluate(self.creature, self.world, args, location)
