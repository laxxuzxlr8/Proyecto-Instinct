"""Entidades que viven en el mundo: terreno, objeto y criatura.

Comparten que ocupan una casilla y tienen una reserva que se les puede quitar
a golpes (clase base Entity), y se diferencian en el resto. Una Creature
referencia su CreatureSpecies (datos compartidos de la especie) y guarda su
estado propio (vida, edad, posición).
"""


class Entity:
    """Algo que ocupa una casilla y tiene una reserva atacable."""
    walkable = False

    def __init__(self, name, reserve):
        self.name = name
        self.reserve = reserve

    def damage(self, amount):
        self.reserve -= amount


class Terrain(Entity):
    walkable = True

    def __init__(self, name, char, resource_max, regen, move_noise=1, conceals=False, infectable=True):
        super().__init__(name, reserve=resource_max)
        self.char = char
        self.resource_max = resource_max
        self.regen = regen
        self.move_noise = move_noise      # multiplicador del ruido al moverse encima
        self.conceals = conceals          # oculta de la vista a quien está encima
        self.infectable = infectable      # si las esporas pueden prender en esta casilla

    def regenerate(self):
        self.reserve = min(self.reserve + self.regen, self.resource_max)

    def on_tick(self, world, x, y):
        """Avanza un tick en esta casilla. Devuelve una lista de cambios de
        terreno (x, y, nuevo_terreno) a aplicar tras recorrer toda la grilla, o
        None si no cambia nada del tablero."""
        self.regenerate()
        return None

    def on_placed(self, base_terrain):
        """Gancho que se dispara al colocar este terreno en una casilla al
        construir la grilla. El terreno base del mapa sirve de referencia a
        quien lo necesite."""
        return None

    def clone(self):
        return Terrain(self.name, self.char, self.resource_max, self.regen,
                       self.move_noise, self.conceals, self.infectable)


class Object(Entity):
    walkable = False

    def __init__(self, name, char, resource_max):
        super().__init__(name, reserve=resource_max)
        self.char = char
        self.resource_max = resource_max

    def clone(self):
        return Object(self.name, self.char, self.resource_max)

    def on_tick(self, world, x, y):
        """Avanza un tick para este ocupante. Devuelve cambios a aplicar tras la
        pasada (x, y, ...), o None si no pasa nada."""
        return None


class Creature(Entity):
    walkable = False

    def __init__(self, species, x=None, y=None):
        super().__init__(species.name, reserve=species.health)
        self.species = species
        self.age = 0
        self.x = x
        self.y = y
        self.pc = 0            # puntero de instrucción: dónde se quedó (empieza en start)
        self.variables = {}    # memoria propia: conserva su valor entre turnos
        self.asleep_turns = 0  # turnos de sueño pendientes que dejó wait(n)
        self.infected = species.infected   # estado propio, parte del default de la especie
        self.ammo = species.ammo           # municion: se gasta al disparar
        self.bite_timer = 0                # ticks que faltan para convertirse tras una mordida
        self.pending_species = None        # especie en la que se convertirá al expirar la mordida

    @property
    def health(self):
        return self.reserve

    @health.setter
    def health(self, value):
        self.reserve = value

    @property
    def faction(self):
        return self.species.faction

    @property
    def vision(self):
        return self.species.vision

    @property
    def hearing(self):
        return self.species.hearing

    @property
    def lifespan(self):
        return self.species.lifespan

    def convert_to(self, species):
        """Se transforma en el sitio en otra especie (p. ej. al completarse una
        mordida): cambia la especie de referencia y reinicia su ejecución."""
        self.species = species
        self.pc = 0
        self.variables = {}
        self.infected = 1
        self.bite_timer = 0
        self.pending_species = None


class Spores(Terrain):
    """Terreno de esporas: daña a los humanos y cura a los infectados que lo
    pisan, se expande a casillas vecinas y, combatido hasta agotarse, revierte
    al terreno que tenía debajo."""
    SPORE_DAMAGE = 3
    SPORE_HEAL = 3
    SPREAD_CHANCE = 0.15

    def __init__(self, name, char, resource_max, regen,
                 move_noise=1, conceals=False, infectable=True, under=None):
        super().__init__(name, char, resource_max, regen, move_noise, conceals, infectable=False)
        self.under = under                 # terreno al que revierte al agotarse

    def clone(self):
        bajo = self.under.clone() if self.under is not None else None
        return Spores(self.name, self.char, self.resource_max, self.regen,
                      self.move_noise, self.conceals, under=bajo)

    def on_placed(self, base_terrain):
        if self.under is None:             # esporas pintadas en el mapa: su 'debajo' es la base
            self.under = base_terrain.clone()

    def _affect_occupant(self, world, x, y):
        occupant = world.grid.occupant_at(x, y)
        if occupant is None or occupant not in world.creatures:
            return
        if occupant.infected:
            occupant.health += self.SPORE_HEAL
        else:
            occupant.health -= self.SPORE_DAMAGE
            if occupant.reserve <= 0:
                world.kill_creature(occupant)

    def _spread_target(self, world, x, y):
        if world.rng.random() >= self.SPREAD_CHANCE:
            return None
        candidates = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if world.grid.in_bounds(nx, ny) and world.grid.terrain_at(nx, ny).infectable:
                    candidates.append((nx, ny))
        if not candidates:
            return None
        return world.rng.choice(candidates)

    def on_tick(self, world, x, y):
        self._affect_occupant(world, x, y)
        self.regenerate()
        if self.reserve <= 0:              # combatidas hasta agotarse: revierten al terreno de debajo
            return [(x, y, self.under)]
        target = self._spread_target(world, x, y)
        if target is not None:
            nx, ny = target
            under = world.grid.terrain_at(nx, ny).clone()
            child = Spores(self.name, self.char, self.resource_max, self.regen,
                           self.move_noise, self.conceals, under=under)
            return [(nx, ny, child)]
        return None


# Registro Factory: un 'behavior' del .te -> la subclase de terreno que lo implementa.
TERRAIN_BEHAVIORS = {"spores": Spores}


RAISE_TICKS = 8        # ticks que tarda un cadáver en reanimar


class Corpse(Object):
    """Cadáver de un humano caído ante un cordyceps: tras unos ticks reanima en
    una criatura de la especie que lo mató."""
    def __init__(self, species_to_raise, raise_timer=RAISE_TICKS):
        super().__init__("Corpse", "%", resource_max=1)
        self.species_to_raise = species_to_raise
        self.raise_timer = raise_timer

    def on_tick(self, world, x, y):
        self.raise_timer -= 1
        if self.raise_timer <= 0:
            return [(x, y, self.species_to_raise)]
        return None


class Barricade(Object):
    """Muro destructible que una criatura levanta con build, gastando su vida.
    No tiene comportamiento propio: bloquea el paso como cualquier objeto y
    muere por cull_dead_objects cuando lo derriban a reserve <= 0."""
    def __init__(self, reserve):
        super().__init__("Barricade", "=", resource_max=reserve)


TRAP_DAMAGE = 30        # daño al detonar
TRAP_SNARE_TICKS = 3    # ticks que la víctima queda inmóvil (asleep_turns)


class Trap(Object):
    """Cepo que un Trapper siembra con la acción trap. Detona cuando una
    criatura de OTRA facción queda adyacente: le hace daño y la deja inmóvil
    unos ticks, y se consume. No reacciona ante los suyos (misma facción)."""
    def __init__(self, amount, faction):
        super().__init__("Trap", "^", resource_max=amount)
        self.faction = faction

    def on_tick(self, world, x, y):
        for ny in (y - 1, y, y + 1):
            for nx in (x - 1, x, x + 1):
                if nx == x and ny == y:
                    continue
                if not world.grid.in_bounds(nx, ny):
                    continue
                victim = world.grid.occupant_at(nx, ny)
                if victim in world.creatures and victim.faction != self.faction:
                    victim.damage(TRAP_DAMAGE)
                    victim.asleep_turns = TRAP_SNARE_TICKS
                    self.reserve = 0           # gastado: cull_dead_objects lo retira
                    return None
        return None
