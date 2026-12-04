"""El mundo: envuelve la grilla y guarda el estado que las acciones y las
percepciones necesitan (criaturas vivas, aleatoriedad, rugidos, registro).

La aleatoriedad sale de un único generador con semilla para que una misma
simulación se pueda repetir idéntica.
"""
import random

from world.entities import Creature, Corpse, Barricade, Trap, SporeContamination
from runtime.noise import ROAR_LOUDNESS, SHOOT_LOUDNESS

BITE_CHANCE = 0.3          # probabilidad de que un golpe no mortal de cordyceps muerda
BITE_CHANCE_SHELTERED = 0.05   # ...muy reducida si la víctima está cobijada por un Refugio
INCUBATION_TICKS = 7       # ticks desde la mordida hasta la conversión
RELOAD_COST = 20           # reserva que un recargue gasta de la fuente (estructura o Supplies)


class World:
    def __init__(self, grid, seed=0):
        self.grid = grid
        self.creatures = []          # criaturas vivas
        self.rng = random.Random(seed)
        self.tick = 0
        self.sounds_prev = []        # [(x, y, loudness, value, kind)] que se oyen este turno
        self.sounds_current = []     # emitidos en este tick
        self.fx_current = []         # señales visuales direccionales emitidas en este tick
        self.fx_prev = []            # las del tick recién cerrado, que la app lee para pintar
        self.events = []             # [(tick, kind, nombre, texto)] en orden; registra el feed de la partida
        self.project_object_fields() # deja los campos de los objetos listos para el primer turno

    def add_creature(self, creature, x, y):
        self.grid.place(creature, x, y)
        self.creatures.append(creature)

    def remove_creature(self, creature):
        if creature.x is not None:
            self.grid.remove(creature.x, creature.y)
        if creature in self.creatures:
            self.creatures.remove(creature)

    def kill_creature(self, creature, killer=None):
        x, y = creature.x, creature.y                  # antes de quitarla (remove borra x, y)
        self.remove_creature(creature)
        if killer is not None and killer.infected and not creature.infected:
            self.grid.cell_at(x, y).occupant = Corpse(killer.species)
        if killer is not None:
            self.log_event("death", creature.name, f"cayó ante {killer.name}")
        else:
            self.log_event("death", creature.name, "murió")

    def build_barricade(self, x, y, amount):
        """Coloca una barricada recién construida en la casilla. La acción build
        ya comprobó que la casilla está libre y descontó la vida del constructor."""
        self.grid.cell_at(x, y).occupant = Barricade(amount)

    def place_trap(self, x, y, amount, faction):
        """Coloca un cepo recién puesto. La acción trap ya comprobó casilla
        libre y descontó la vida del trampero."""
        self.grid.cell_at(x, y).occupant = Trap(amount, faction)

    def stock_into(self, creature, x, y, amount):
        """Deposita 'amount' de vida del actor en la reserva de una estructura
        aliada adyacente, con conversión 1:2 (1 de vida = 2 a la estructura).
        No hace nada si no hay estructura propia en la casilla."""
        if not self.grid.in_bounds(x, y):
            return
        occ = self.grid.occupant_at(x, y)
        if occ is None or occ in self.creatures:
            return
        if getattr(occ, "owner", None) != creature.faction:
            return
        creature.health -= amount
        occ.reserve = min(occ.reserve + amount * 2, occ.resource_max)

    def reload_from(self, creature, x, y):
        """Recarga la munición del actor a tope desde una fuente adyacente: una
        estructura aliada (owner == su facción) o una caja "Supplies"; gasta
        RELOAD_COST de la reserva de la fuente. No hace nada si el actor no lleva
        arma, ya está a tope, no hay fuente válida o la fuente está agotada."""
        if creature.species.ammo <= 0 or creature.ammo >= creature.species.ammo:
            return
        if not self.grid.in_bounds(x, y):
            return
        occ = self.grid.occupant_at(x, y)
        if occ is None or occ in self.creatures:
            return
        if getattr(occ, "owner", None) != creature.faction and occ.name != "Supplies":
            return
        if occ.reserve <= 0:
            return
        creature.ammo = creature.species.ammo
        occ.reserve = max(0, occ.reserve - RELOAD_COST)

    def try_bite(self, attacker, victim):
        if victim.bite_timer > 0:                      # ya sentenciada: no se reinicia
            return
        sheltered = self.grid.terrain_at(victim.x, victim.y).is_sheltered
        chance = BITE_CHANCE_SHELTERED if sheltered else BITE_CHANCE
        if self.rng.random() < chance:
            victim.bite_timer = INCUBATION_TICKS
            victim.pending_species = attacker.species
            self.log_say(victim, "me han mordido")

    def spawn(self, species, x, y, health):
        child = Creature(species, x, y)
        child.health = health
        self.grid.place(child, x, y)
        self.creatures.append(child)
        return child

    def emit_sound(self, x, y, loudness, value="", kind="other"):
        self.sounds_current.append((x, y, loudness, value, kind))

    def record_roar(self, creature, text):
        # roar es un sonido más: fuerte (ROAR_LOUDNESS) y con mensaje (value);
        # además se anota en el feed para que se vea quién avisó y con qué mensaje
        self.emit_sound(creature.x, creature.y, ROAR_LOUDNESS, text, "roar")
        self.log_event("roar", creature.name, f"rugió: {text}")

    def record_shot(self, creature):
        # un disparo es un sonido propio: muy fuerte y sin mensaje
        self.emit_sound(creature.x, creature.y, SHOOT_LOUDNESS, "", "shoot")

    def emit_fx(self, kind, x, y, tx, ty):
        """Registra una señal visual direccional: su tipo, la casilla de origen
        (x, y) y la de destino/impacto (tx, ty). Es solo un dato de salida para
        que la app lo dibuje; no afecta a la simulación."""
        self.fx_current.append((kind, x, y, tx, ty))

    def log_event(self, kind, name, text):
        """Registra un evento del feed de la partida sellado con el tick actual."""
        self.events.append((self.tick, kind, name, text))

    def log_say(self, creature, value):
        self.log_event("say", creature.name, value)

    def log_error(self, creature, error):
        self.log_event("error", creature.name, str(error))

    @property
    def log(self):
        return [(name, text) for (_t, kind, name, text) in self.events if kind == "say"]

    @property
    def errors(self):
        return [(name, text) for (_t, kind, name, text) in self.events if kind == "error"]

    def age_and_cull(self):
        for creature in list(self.creatures):       # copia: vamos a mutar la lista
            creature.health -= 1
            creature.age += 1
            if creature.health <= 0 or creature.age >= creature.lifespan:
                self.kill_creature(creature)

    def advance_infections(self):
        for creature in list(self.creatures):
            if creature.bite_timer > 0:
                creature.bite_timer -= 1
                if creature.bite_timer <= 0:
                    viejo = creature.name
                    especie = creature.pending_species
                    creature.convert_to(especie)
                    self.log_event("infection", viejo, f"se convirtió en {especie.name}")

    def tick_terrain(self):
        """Avanza un tick cada suelo y aplica, al final, las operaciones que piden
        las esporas (propagarse a una vecina o limpiarse), para no mutar la grilla
        mientras se recorre."""
        ops = []
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                result = self.grid.terrain_at(x, y).on_tick(self, x, y)
                if result:
                    ops.extend(result)
        for op in ops:
            if op[0] == "clean":
                self.grid.terrain_at(op[1], op[2]).spores = None
            elif op[0] == "contaminate":
                destino = self.grid.terrain_at(op[1], op[2])
                if destino.infectable_now and destino.spores is None:
                    destino.spores = SporeContamination()

    def tick_objects(self):
        raised = []                                    # (x, y, species) a reanimar al final
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                occupant = self.grid.occupant_at(x, y)
                if occupant is not None and occupant not in self.creatures:
                    result = occupant.on_tick(self, x, y)
                    if result:
                        raised.extend(result)
        for (x, y, species) in raised:
            self.grid.remove(x, y)                     # retira el cadáver
            self.spawn(species, x, y, species.health)
            self.log_event("infection", species.name, "reanimó")

    def project_object_fields(self):
        """Recalcula los campos que proyectan los objetos: apaga los flags
        transitorios de todas las casillas y deja que cada objeto vuelva a
        estampar lo suyo. Al hacerse cada tick, un objeto destruido deja de
        proyectar y su zona se apaga sola; dos emisores solapados se combinan."""
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                terrain = self.grid.terrain_at(x, y)
                terrain.shelter_projected = False
                if terrain.spores is not None:
                    terrain.spores.reinforced = False
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                occ = self.grid.occupant_at(x, y)
                if occ is not None and occ not in self.creatures:
                    occ.project_field(self, x, y)

    def cull_dead_objects(self):
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                occupant = self.grid.occupant_at(x, y)
                if occupant is not None and occupant not in self.creatures and occupant.reserve <= 0:
                    self.grid.remove(x, y)

    def swap_sounds(self):
        self.sounds_prev = self.sounds_current       # lo de este tick se oirá el siguiente
        self.sounds_current = []

    def swap_fx(self):
        """Cierra el buffer de señales del tick: lo emitido pasa a fx_prev (lo que
        la app pintará) y se vacía el buffer en curso."""
        self.fx_prev = self.fx_current
        self.fx_current = []

    def end_of_tick(self):          # cierre del tick: envejecer, regenerar y limpiar, en orden
        self.age_and_cull()
        self.advance_infections()
        self.project_object_fields()
        self.tick_terrain()
        self.tick_objects()
        self.cull_dead_objects()
        self.swap_sounds()
        self.swap_fx()
