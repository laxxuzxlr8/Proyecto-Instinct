"""El estado de la aplicación: dos fases (preparación y simulación) y el reloj.

Es lógica pura, sin pygame. En preparación se monta el escenario (delegando en
Preparation); en simulación avanza el tiempo. El reloj corre en update(dt_ms):
acumula el tiempo transcurrido y ejecuta los ticks que tocan a la velocidad
actual, para que no dependa del framerate real.
"""
from world.entities import Creature
from runtime.simulation import Simulation
from app.preparation import Preparation
from app.animation import MovementAnimator
from app.effects import EffectsAnimator


class App:
    SPEEDS = (1, 2, 4)                      # ticks por segundo (1x / 2x / 4x)

    def __init__(self, library, load_errors=()):
        self.preparation = Preparation(library)
        self.phase = "preparation"
        self.simulation = None
        self.paused = False
        self.speed = 1                      # 1x por defecto
        self._accum = 0.0
        self._initial = []
        self.load_errors = [str(e) for e in load_errors]
        self.animator = MovementAnimator()
        self.effects = EffectsAnimator()
        self.inspected = None
        self.following = False
        self.show_noise = False             # visor de ruido (heatmap) apagado por defecto

    @property
    def world(self):
        return self.preparation.world

    def play(self):
        if self.phase != "preparation":
            return
        self._initial = [(c.species, c.x, c.y) for c in self.world.creatures]
        self.simulation = Simulation(self.world)
        self.animator = MovementAnimator()
        self.effects = EffectsAnimator()
        self.inspected = None
        self.following = False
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
        self.inspected = None
        self.following = False
        self.phase = "preparation"

    def inspect_at(self, x, y):
        """Selecciona lo que haya en la casilla (la criatura, o la casilla para
        objeto/terreno). Solo durante la simulación."""
        if self.phase != "running" or not self.world.grid.in_bounds(x, y):
            return
        occ = self.world.grid.occupant_at(x, y)
        if occ in self.world.creatures:
            self.inspected = ("creature", occ)
        else:
            self.inspected = ("tile", x, y)

    def clear_inspection(self):
        self.inspected = None

    def inspected_target(self):
        """El objetivo vigente; si era una criatura que ya murió, se limpia."""
        if self.inspected is not None and self.inspected[0] == "creature" \
                and self.inspected[1] not in self.world.creatures:
            self.inspected = None
        return self.inspected

    def toggle_follow(self):
        self.following = not self.following

    def toggle_noise_overlay(self):
        """Enciende o apaga el visor de ruido (tinte de calor del terreno)."""
        self.show_noise = not self.show_noise

    def toggle_pause(self):
        if self.phase == "running":
            self.paused = not self.paused

    def set_speed(self, tps):
        self.speed = tps

    def step(self):
        if self.phase == "running":
            self.animator.begin_tick(self.world.creatures)
            self.effects.begin_tick(self.world)
            self.simulation.run_tick()
            self.animator.end_tick(self.world.creatures)
            self.effects.end_tick(self.world)

    def update(self, dt_ms):
        if self.phase != "running" or self.paused:
            return
        self._accum += dt_ms
        interval = 1000.0 / self.speed
        while self._accum >= interval:
            self.animator.begin_tick(self.world.creatures)
            self.effects.begin_tick(self.world)
            self.simulation.run_tick()
            self.animator.end_tick(self.world.creatures)
            self.effects.end_tick(self.world)
            self._accum -= interval

    def advance_anim(self, dt_ms):
        """Avanza los relojes de las animaciones (movimiento y efectos). El bucle
        principal lo llama cada frame, también en pausa, para que un deslizamiento
        o un destello en curso terminen."""
        self.animator.advance(dt_ms)
        self.effects.advance(dt_ms)

    def log_lines(self):
        """Feed de la partida como lista de (tipo, texto) para pintar con color.
        Los errores de carga van primero (sin tick); el resto lleva prefijo de tick
        y se colapsan los eventos consecutivos idénticos con un contador ×N."""
        lines = [("loaderror", e) for e in self.load_errors]
        colapsados = []                      # [(tick, kind, name, text, count)]
        for tick, kind, name, text in self.world.events:
            if colapsados and colapsados[-1][1:4] == (kind, name, text):
                prev = colapsados[-1]
                colapsados[-1] = (tick, kind, name, text, prev[4] + 1)
            else:
                colapsados.append((tick, kind, name, text, 1))
        for tick, kind, name, text, count in colapsados:
            sep = ": " if kind in ("say", "error") else " "
            linea = f"t{tick} {name}{sep}{text}"
            if count > 1:
                linea += f" ×{count}"
            lines.append((kind, linea))
        return lines
