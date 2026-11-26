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
    def __init__(self, name, char, resource_max, regen,
                 move_noise=1, conceals=False, infectable=True, is_shelter=False,
                 walkable=True):
        super().__init__(name, reserve=resource_max)
        self.char = char
        self.resource_max = resource_max
        self.regen = regen
        self.move_noise = move_noise      # multiplicador del ruido al moverse encima
        self.conceals = conceals          # oculta de la vista a quien está encima
        self.infectable = infectable      # si las esporas pueden prender en esta casilla
        self.is_shelter = is_shelter      # refugio: suelo seguro, las esporas no prenden
        self.walkable = walkable          # si una criatura puede pisar esta casilla
        self.spores = None                # contaminación por esporas, si la hay (modificador)
        self.shelter_projected = False    # refugio proyectado por un objeto Refugio este tick (transitorio)

    def damage(self, amount):
        """Quita 'amount' a la superficie activa: a las esporas si la casilla está
        contaminada (así se combaten), si no a la reserva del suelo."""
        if self.spores is not None:
            self.spores.damage(amount)
        else:
            super().damage(amount)

    @property
    def active_reserve(self):
        """Reserva de lo que hay en la superficie: densidad de esporas si está
        contaminada, reserva del suelo si no."""
        return self.spores.density if self.spores is not None else self.reserve

    @property
    def is_sheltered(self):
        """Si la casilla es refugio AHORA: baqueada por el mapa ('_') o proyectada
        por un objeto Refugio vecino este tick."""
        return self.is_shelter or self.shelter_projected

    @property
    def infectable_now(self):
        """Infectable de verdad este tick: el refugio (de mapa o proyectado) la hace
        inmune a las esporas sin tener que baquear y luego revertir 'infectable'."""
        return self.infectable and not self.is_sheltered

    @property
    def display_char(self):
        """Carácter para la vista de consola: el del modificador si lo hay."""
        if self.spores is not None:
            return "*"
        if self.is_shelter:
            return "_"
        return self.char

    def regenerate(self):
        self.reserve = min(self.reserve + self.regen, self.resource_max)

    def on_tick(self, world, x, y):
        """Avanza un tick en la casilla: regenera el suelo y, si está contaminada,
        delega en las esporas (ops diferidas). (La cura del refugio la reparte el
        objeto Refugio, que gasta provisiones de su reserva.)"""
        self.regenerate()
        if self.spores is not None:
            return self.spores.on_tick(world, x, y)
        return None

    def clone(self):
        return Terrain(self.name, self.char, self.resource_max, self.regen,
                       self.move_noise, self.conceals, self.infectable,
                       self.is_shelter, self.walkable)


class Object(Entity):
    walkable = False
    EXTRA_INT_KEYS = {}      # claves enteras opcionales propias de la clase, cargables del .ob

    def __init__(self, name, char, resource_max):
        super().__init__(name, reserve=resource_max)
        self.char = char
        self.resource_max = resource_max
        self.owner = None                 # facción dueña (estructuras); None = sin dueño

    def clone(self):
        return Object(self.name, self.char, self.resource_max)

    def on_tick(self, world, x, y):
        """Avanza un tick para este ocupante. Devuelve cambios a aplicar tras la
        pasada (x, y, ...), o None si no pasa nada."""
        return None

    def project_field(self, world, x, y):
        """Los objetos de efecto de área reescriben esto para marcar las casillas
        de alrededor cada tick. Por defecto un objeto no proyecta nada."""
        return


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
        self.last_action = None   # última acción que consumió turno (para el inspector)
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
        self.name = species.name           # adopta el nombre de la nueva especie (se ve en name(x,y) y el feed)
        self.pc = 0
        self.variables = {}
        self.last_action = None
        self.infected = 1
        self.bite_timer = 0
        self.pending_species = None


class SporeContamination:
    """Contaminación por esporas que un suelo puede tener (modificador, no terreno).
    Daña a los humanos y cura a los infectados encima, se propaga a vecinas y, si se
    la combate hasta agotar su densidad, se limpia (el suelo queda intacto)."""
    DAMAGE = 3
    HEAL = 3
    SPREAD_CHANCE = 0.15
    MAX_DENSITY = 100
    REGEN = 5
    DECAY = 8

    def __init__(self, density=MAX_DENSITY):
        self.density = density
        self.reinforced = False       # una fuente la ha reforzado este tick (transitorio)

    def damage(self, amount):
        self.density -= amount

    def _affect_occupant(self, world, x, y):
        occupant = world.grid.occupant_at(x, y)
        if occupant is None or occupant not in world.creatures:
            return
        if occupant.infected:
            occupant.health += self.HEAL
        else:
            occupant.health -= self.DAMAGE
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
                if not world.grid.in_bounds(nx, ny):
                    continue
                vecina = world.grid.terrain_at(nx, ny)
                if vecina.infectable_now and vecina.spores is None:
                    candidates.append((nx, ny))
        if not candidates:
            return None
        return world.rng.choice(candidates)

    def on_tick(self, world, x, y):
        """Afecta al ocupante, actualiza la densidad (regenera si una fuente la
        refuerza este tick, si no decae) y pide (diferido) propagarse a una vecina
        o limpiarse. Solo las reforzadas propagan: así la mancha queda acotada al
        radio de la fuente viva y se reseca sola cuando esta muere."""
        self._affect_occupant(world, x, y)
        if self.reinforced:
            self.density = min(self.density + self.REGEN, self.MAX_DENSITY)
        else:
            self.density -= self.DECAY
        if self.density <= 0:
            return [("clean", x, y)]
        if self.reinforced:
            target = self._spread_target(world, x, y)
            if target is not None:
                return [("contaminate", target[0], target[1])]
        return None


def apply_spores(terrain):
    """Contamina un suelo (le añade el componente de esporas)."""
    terrain.spores = SporeContamination()


SHELTER_HEAL = 3           # vida que un refugio regenera por tick a un firefly encima


def apply_shelter(terrain):
    """Marca un suelo como refugio de mapa: seguro e inmune a las esporas (la
    inmunidad la calcula Terrain.infectable_now a partir de is_sheltered)."""
    terrain.is_shelter = True


# Un carácter de mapa que no es terreno ni objeto: aplica un modificador al suelo.
TERRAIN_MODIFIERS = {"*": apply_spores, "_": apply_shelter}


RAISE_TICKS = 8        # ticks que tarda un cadáver en reanimar
CORPSE_RESERVE = 20    # vida del cadáver: rematarlo (para que no reanime) cuesta golpes


class Corpse(Object):
    """Cadáver de un humano caído ante un cordyceps: tras unos ticks reanima en
    una criatura de la especie que lo mató. Se le puede atacar para destruirlo
    antes (cull_dead_objects lo retira a reserva <= 0) y evitar la reanimación."""
    def __init__(self, species_to_raise, raise_timer=RAISE_TICKS):
        super().__init__("Corpse", "%", resource_max=CORPSE_RESERVE)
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


class Refugio(Object):
    """Base firefly: proyecta el refugio (Shelter, inmunidad a esporas) en sus
    casillas adyacentes y, con sus provisiones (reserve), cura a los aliados que se
    cobijan allí. La cura gasta provisiones y no baja del suelo estructural; sin
    provisiones, no cura. Al derribarlo (reserve<=0, lo retira cull_dead_objects)
    deja de proyectar y de curar."""
    SHELTER_RADIUS = 1
    BASE_LIFE = 60          # suelo de reserva: su vida estructural; debajo no hay provisiones
    RATION_UPKEEP = 3       # provisiones que gasta por tick mientras cura (coste fijo)

    def __init__(self, name="Refugio", char="R", resource_max=80):
        super().__init__(name, char, resource_max)
        self.owner = "fireflies"

    def clone(self):
        return Refugio(self.name, self.char, self.resource_max)

    def project_field(self, world, x, y):
        """Marca como refugio las casillas adyacentes (radio SHELTER_RADIUS)
        poniéndoles shelter_projected; el mundo recalcula este campo cada tick."""
        r = self.SHELTER_RADIUS
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if world.grid.in_bounds(nx, ny):
                    world.grid.terrain_at(nx, ny).shelter_projected = True

    def on_tick(self, world, x, y):
        """Reparte provisiones: mientras le quede comida (reserve por encima del
        suelo) cura a los aliados heridos de las casillas adyacentes y gasta un
        upkeep fijo, sin bajar del suelo. Sin provisiones, no cura."""
        if self.reserve <= self.BASE_LIFE:
            return None
        healed = False
        r = self.SHELTER_RADIUS
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if not world.grid.in_bounds(nx, ny):
                    continue
                occ = world.grid.occupant_at(nx, ny)
                if occ in world.creatures and occ.faction == self.owner \
                        and occ.health < occ.species.health:
                    occ.health = min(occ.health + SHELTER_HEAL, occ.species.health)
                    healed = True
        if healed:
            self.reserve = max(self.BASE_LIFE, self.reserve - self.RATION_UPKEEP)
        return None


class Hive(Object):
    """Nido de esporas cordyceps: mientras vive mantiene contaminado y reforzado su
    entorno dentro de un radio (lo hace World.project_object_fields cada tick). Al
    derribarlo (reserve<=0, lo retira cull_dead_objects) deja de reforzar y la zona
    se reseca sola por decaimiento."""
    SPREAD_RADIUS = 2        # radio de contaminación por defecto
    EXTRA_INT_KEYS = {"spread_radius": SPREAD_RADIUS}

    def __init__(self, name="Hive", char="H", resource_max=60, spread_radius=SPREAD_RADIUS):
        super().__init__(name, char, resource_max)
        self.owner = "cordyceps"
        self.spread_radius = spread_radius

    def clone(self):
        return Hive(self.name, self.char, self.resource_max, self.spread_radius)

    def project_field(self, world, x, y):
        """Siembra esporas en las casillas infectables de su radio sin ellas y marca
        como reforzadas todas las del radio, para que no decaigan mientras viva. El
        mundo lo recalcula cada tick: al morir el nido, deja de reforzar."""
        r = self.spread_radius
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if not world.grid.in_bounds(nx, ny):
                    continue
                vecina = world.grid.terrain_at(nx, ny)
                if not vecina.infectable_now:
                    continue
                if vecina.spores is None:
                    apply_spores(vecina)
                vecina.spores.reinforced = True
