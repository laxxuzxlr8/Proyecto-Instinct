"""El motor de ticks: avanza el mundo en el tiempo.

Un tick da un turno a cada criatura viva (en orden sorteado con el generador
sembrado del mundo) y luego aplica el cierre del tick. Orquesta el tiempo; las
mutaciones de estado del mundo son métodos de World.
"""
from language.errors import InstinctRuntimeError
from runtime.interpreter import run_turn
from runtime.turn_context import TurnContext


class Simulation:
    def __init__(self, world):
        self.world = world

    def run_tick(self):
        for creature in self._turn_order():
            if creature not in self.world.creatures:
                continue                        # murió durante este tick
            if creature.asleep_turns > 0:
                creature.asleep_turns -= 1
                continue                        # dormida: el turno pasa sin ejecutar
            ctx = TurnContext(creature, self.world)
            try:
                run_turn(creature.species.program, creature, ctx)
            except InstinctRuntimeError as error:
                self.world.log_error(creature, error)   # error de ejecución: se registra...
                self.world.remove_creature(creature)     # ...y la criatura muere en el acto
        self.world.end_of_tick()
        self.world.tick += 1

    def run(self, ticks):
        for _ in range(ticks):
            self.run_tick()

    def _turn_order(self):
        order = list(self.world.creatures)      # foto al inicio: las nacidas hoy no entran
        self.world.rng.shuffle(order)
        return order
