"""El estado de la aplicación: dos fases (preparación y simulación) y el reloj.

Es lógica pura, sin pygame. En preparación se monta el escenario (delegando en
Preparation); en simulación avanza el tiempo. El reloj corre en update(dt_ms):
acumula el tiempo transcurrido y ejecuta los ticks que tocan a la velocidad
actual, para que no dependa del framerate real.
"""
from world.entities import Creature
from runtime.simulation import Simulation
from app.preparation import Preparation


class App:
    SPEEDS = (2, 10, 30)                    # ticks por segundo

    def __init__(self, library):
        self.preparation = Preparation(library)
        self.phase = "preparation"
        self.simulation = None
        self.paused = False
        self.speed = 10
        self._accum = 0.0
        self._initial = []

    @property
    def world(self):
        return self.preparation.world

    def play(self):
        if self.phase != "preparation":
            return
        self._initial = [(c.species, c.x, c.y) for c in self.world.creatures]
        self.simulation = Simulation(self.world)
        self.phase = "running"
        self.paused = False
        self._accum = 0.0

    def restart(self):
        if self.phase != "running":
            return
        self.preparation.select_map(self.preparation.map_index)   # mundo fresco, vacío
        for species, x, y in self._initial:
            self.world.add_creature(Creature(species), x, y)
        self.simulation = None
        self.phase = "preparation"

    def toggle_pause(self):
        if self.phase == "running":
            self.paused = not self.paused

    def set_speed(self, tps):
        self.speed = tps

    def step(self):
        if self.phase == "running":
            self.simulation.run_tick()

    def update(self, dt_ms):
        if self.phase != "running" or self.paused:
            return
        self._accum += dt_ms
        interval = 1000.0 / self.speed
        while self._accum >= interval:
            self.simulation.run_tick()
            self._accum -= interval
