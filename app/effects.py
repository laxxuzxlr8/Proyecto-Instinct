"""Señales visuales de acción (familia A): estado visual derivado, puro.

El modelo avanza a ticks discretos y aplica sus efectos sobre sí mismo; esta
clase DEDUCE qué pasó comparando una foto del mundo antes y después de cada tick
(muerte, nacimiento, conversión, objeto nuevo y —al añadir los tintes— daño y
cura) y mantiene efectos transitorios con su propio reloj, para que el render los
dibuje como destellos. No usa pygame ni la geometría de la ventana: solo
coordenadas de casilla, colores y milisegundos.
"""
import math


class EffectsAnimator:
    DEATH_MS = 350
    BIRTH_MS = 320
    POOF_MS = 300
    CONVERT_MS = 380
    DAMAGE_MS = 220
    HEAL_MS = 300
    # El desgaste de edad resta -1 de salud a todos cada tick; solo contamos daño
    # si la caída lo supera, y cura si hay ganancia neta (si cambia, ajustar).
    DAMAGE_MIN_DROP = 2
    HEAL_MIN_GAIN = 1
    TINT_ALPHA_MAX = 160
    DAMAGE_COLOR = (230, 60, 60)
    HEAL_COLOR = (80, 210, 90)
    LUNGE_MS = 200
    LUNGE_PEAK = 0.3           # cuánto se asoma el atacante hacia su objetivo (en casillas)
    TRACER_MS = 180
    ROAR_MS = 420
    DESTROY_MS = 300

    def __init__(self):
        self._prev = {}            # {criatura: (x, y, salud, especie)}
        self._prev_objects = {}    # {(x, y): nombre}
        self._prev_obj_reserve = {}  # {objeto: reserva} para teñir los que reciben daño
        self.tints = []            # [{creature, color, age, dur}]
        self.overlays_fx = []      # [{kind, x, y, age, dur}]
        self.lunges = []           # [{creature, dx, dy, age, dur}] empujones de ataque activos
        self.tracers_fx = []       # [{x, y, tx, ty, age, dur}] trazadoras de disparo activas

    def begin_tick(self, world):
        """Fotografía el mundo ANTES del tick: criaturas y objetos por casilla."""
        self._prev = {c: (c.x, c.y, c.health, c.species) for c in world.creatures}
        self._prev_objects = self._scan_objects(world)
        self._prev_obj_reserve = self._scan_object_reserves(world)

    def end_tick(self, world):
        """Tras el tick, deduce los efectos comparando con la foto."""
        current = set(world.creatures)
        for c, (px, py, _ph, _ps) in self._prev.items():
            if c not in current:
                self._add_overlay("death", px, py, self.DEATH_MS)
        for c in world.creatures:
            prev = self._prev.get(c)
            if prev is None:
                self._add_overlay("birth", c.x, c.y, self.BIRTH_MS)
                continue
            _px, _py, phealth, pspecies = prev
            if c.species is not pspecies:
                self._add_overlay("convert", c.x, c.y, self.CONVERT_MS)
                continue
            delta = c.health - phealth
            if delta <= -self.DAMAGE_MIN_DROP:
                self._add_tint(c, self.DAMAGE_COLOR, self.DAMAGE_MS)
            elif delta >= self.HEAL_MIN_GAIN:
                self._add_tint(c, self.HEAL_COLOR, self.HEAL_MS)
        now_objects = self._scan_objects(world)
        for pos, name in now_objects.items():
            if self._prev_objects.get(pos) != name:
                self._add_overlay("poof", pos[0], pos[1], self.POOF_MS)
        for pos, name in self._prev_objects.items():     # objeto que estaba y ya no = destruido
            if pos not in now_objects and name != "Corpse":   # el Corpse desaparece al reanimar
                self._add_overlay("destroy", pos[0], pos[1], self.DESTROY_MS)
        for occ, reserve in self._scan_object_reserves(world).items():
            prev = self._prev_obj_reserve.get(occ)
            if prev is not None and reserve < prev:       # perdió reserva: lo dañaron o consumieron
                self._add_tint(occ, self.DAMAGE_COLOR, self.DAMAGE_MS)
        for kind, x, y, tx, ty in world.fx_prev:      # señales direccionales emitidas por el motor
            if kind == "lunge":
                occ = world.grid.occupant_at(x, y)
                if occ in world.creatures:            # el atacante sigue vivo en su casilla
                    self.lunges.append({"creature": occ, "dx": tx - x, "dy": ty - y,
                                        "age": 0, "dur": self.LUNGE_MS})
            elif kind == "tracer":
                self.tracers_fx.append({"x": x, "y": y, "tx": tx, "ty": ty,
                                        "age": 0, "dur": self.TRACER_MS})
        for sx, sy, _loud, _val, skind in world.sounds_prev:   # el rugido ya vive en los sonidos
            if skind == "roar":
                self._add_overlay("roar", sx, sy, self.ROAR_MS)

    def advance(self, dt_ms):
        for fx in self.tints:
            fx["age"] += dt_ms
        for fx in self.overlays_fx:
            fx["age"] += dt_ms
        for fx in self.lunges:
            fx["age"] += dt_ms
        for fx in self.tracers_fx:
            fx["age"] += dt_ms
        self.tints = [f for f in self.tints if f["age"] < f["dur"]]
        self.overlays_fx = [f for f in self.overlays_fx if f["age"] < f["dur"]]
        self.lunges = [f for f in self.lunges if f["age"] < f["dur"]]
        self.tracers_fx = [f for f in self.tracers_fx if f["age"] < f["dur"]]

    def overlays(self):
        return [(f["kind"], f["x"], f["y"], f["age"] / f["dur"]) for f in self.overlays_fx]

    def _scan_object_reserves(self, world):
        """Reserva actual de cada objeto del mundo, indexada por su identidad, para
        detectar el daño (una caída de reserva) entre el antes y el después del tick."""
        grid = world.grid
        out = {}
        for y in range(grid.height):
            for x in range(grid.width):
                occ = grid.occupant_at(x, y)
                if occ is not None and occ not in world.creatures:
                    out[occ] = occ.reserve
        return out

    def _scan_objects(self, world):
        grid = world.grid
        out = {}
        for y in range(grid.height):
            for x in range(grid.width):
                occ = grid.occupant_at(x, y)
                if occ is not None and occ not in world.creatures:
                    out[(x, y)] = occ.name
        return out

    def _add_overlay(self, kind, x, y, dur):
        self.overlays_fx.append({"kind": kind, "x": x, "y": y, "age": 0, "dur": dur})

    def _add_tint(self, creature, color, dur):
        self.tints.append({"creature": creature, "color": color, "age": 0, "dur": dur})

    def tracers(self):
        """Trazadoras activas como (origen_x, origen_y, impacto_x, impacto_y,
        progreso 0->1), para que el renderer pinte la línea desvaneciéndose."""
        return [(f["x"], f["y"], f["tx"], f["ty"], f["age"] / f["dur"]) for f in self.tracers_fx]

    def lunge_offset_of(self, creature):
        """Desplazamiento (en casillas) con que se dibuja un atacante durante su
        empujón: nulo al principio y al final, con un pico a media duración en la
        dirección del golpe. (0, 0) si la criatura no tiene lunge activo."""
        for fx in reversed(self.lunges):
            if fx["creature"] is creature:
                mag = self.LUNGE_PEAK * math.sin(math.pi * fx["age"] / fx["dur"])
                return (fx["dx"] * mag, fx["dy"] * mag)
        return (0.0, 0.0)

    def tint_of(self, creature):
        """Color+alfa del tinte activo de la criatura (el más reciente), o None.
        El alfa se desvanece linealmente a lo largo de la duración del efecto."""
        for fx in reversed(self.tints):
            if fx["creature"] is creature:
                r, g, b = fx["color"]
                alpha = round(self.TINT_ALPHA_MAX * (1 - fx["age"] / fx["dur"]))
                return (r, g, b, alpha)
        return None
