"""Tabla de percepciones: nombre -> función que lo calcula mirando el mundo.

En vez de una cadena de ifs, las percepciones son datos: cada nombre apunta a
una pequeña función (creature, world) -> valor. Se calculan al leerlas; como el
tablero no cambia durante el turno hasta la acción que lo cierra, es equivalente
a una foto tomada al inicio del turno, y 'random' sale nuevo en cada lectura.
"""


def _sign(n):
    return (n > 0) - (n < 0)


def _cells_in_vision(creature, world):
    """Casillas del mapa dentro del radio de visión (incluye la propia)."""
    v = creature.vision
    for y in range(creature.y - v, creature.y + v + 1):
        for x in range(creature.x - v, creature.x + v + 1):
            if world.grid.in_bounds(x, y):
                yield x, y


def _scan(creature, world):
    """Clasifica lo visible en (aliados, enemigos, objetos) como posiciones."""
    allies, enemies, objects = [], [], []
    for x, y in _cells_in_vision(creature, world):
        occupant = world.grid.occupant_at(x, y)
        if occupant is None or occupant is creature:
            continue
        if world.grid.is_hidden(x, y):          # oculto en Cover: no se ve
            continue
        if occupant in world.creatures:
            if occupant.faction == creature.faction:
                allies.append((x, y))
            else:
                enemies.append((x, y))
        else:
            objects.append((x, y))
    return allies, enemies, objects


def _nearest(creature, positions):
    """(dist, dx, dy) del más cercano; empate resuelto por orden (dist, y, x) ->
    determinista: mismo tablero, misma elección. (-1, 0, 0) si no hay ninguno."""
    best = None
    best_key = None
    for px, py in positions:
        ddx, ddy = px - creature.x, py - creature.y
        dist = max(abs(ddx), abs(ddy))
        key = (dist, py, px)
        if best_key is None or key < best_key:
            best_key = key
            best = (dist, _sign(ddx), _sign(ddy))
    return best if best is not None else (-1, 0, 0)


def _nearest_pos(creature, positions):
    """(px, py) del más cercano con el mismo desempate que _nearest; None si no hay."""
    best, best_key = None, None
    for px, py in positions:
        dist = max(abs(px - creature.x), abs(py - creature.y))
        key = (dist, py, px)
        if best_key is None or key < best_key:
            best_key, best = key, (px, py)
    return best


def _enemy_infected(creature, world):
    """1 si el enemigo más cercano (el mismo que elige enemy_dx/dy) está
    infectado; 0 si no lo está o no hay enemigo visible."""
    pos = _nearest_pos(creature, _scan(creature, world)[1])
    return world.grid.occupant_at(*pos).infected if pos is not None else 0


def _spore_positions(creature, world):
    """Casillas en visión cuyo terreno tiene esporas."""
    return [(x, y) for x, y in _cells_in_vision(creature, world)
            if world.grid.terrain_at(x, y).spores is not None]


def _cover_positions(creature, world):
    """Casillas en visión cuyo terreno oculta al ocupante (Cover)."""
    return [(x, y) for x, y in _cells_in_vision(creature, world)
            if world.grid.terrain_at(x, y).conceals]


def _supply_positions(creature, world):
    """Casillas en visión ocupadas por un objeto Supplies (el forraje de los fireflies)."""
    out = []
    for x, y in _cells_in_vision(creature, world):
        occ = world.grid.occupant_at(x, y)
        if occ is None or occ in world.creatures:
            continue
        if world.grid.is_hidden(x, y):
            continue
        if occ.name == "Supplies":
            out.append((x, y))
    return out


def _structures(creature, world, mine):
    """Posiciones de estructuras (objetos con owner) en visión. mine=True ->
    owner == mi facción; mine=False -> owner ajeno (ni None ni el mío)."""
    out = []
    for x, y in _cells_in_vision(creature, world):
        occ = world.grid.occupant_at(x, y)
        if occ is None or occ in world.creatures:
            continue
        owner = getattr(occ, "owner", None)
        if owner is None:
            continue
        if (owner == creature.faction) == mine:
            out.append((x, y))
    return out


def _home_reserve(creature, world):
    """Reserva (provisiones) de la estructura propia más cercana en visión; 0 si no hay."""
    pos = _nearest_pos(creature, _structures(creature, world, True))
    return world.grid.occupant_at(*pos).reserve if pos is not None else 0


def _totals(creature, world):
    allies = enemies = 0
    for other in world.creatures:
        if other is creature:
            continue
        if other.faction == creature.faction:
            allies += 1
        else:
            enemies += 1
    return allies + enemies, allies, enemies


def _roars_heard(creature, world):
    """Cuántos roars oye y el valor del último. Un roar se oye si está dentro
    del alcance de oído y su intensidad percibida (loudness - distancia) > 0."""
    heard = []
    for (x, y, loudness, value, kind) in world.sounds_prev:
        if kind != "roar":
            continue
        dist = max(abs(x - creature.x), abs(y - creature.y))
        if dist <= creature.hearing and loudness - dist > 0:
            heard.append(value)
    return len(heard), (heard[-1] if heard else "")


def _dominant_sound(creature, world):
    """(level, dx, dy, dist) del sonido oído más intenso; (0, 0, 0, -1) si silencio.
    Se oye si dist <= hearing y level = loudness - dist > 0. Empate: mayor level,
    luego más cercano, luego orden (y, x) -> determinista (mismo estilo que _nearest)."""
    best, best_key = None, None
    for (sx, sy, loudness, value, kind) in world.sounds_prev:
        ddx, ddy = sx - creature.x, sy - creature.y
        dist = max(abs(ddx), abs(ddy))
        if dist > creature.hearing:
            continue
        level = loudness - dist
        if level <= 0:
            continue
        key = (-level, dist, sy, sx)
        if best_key is None or key < best_key:
            best_key, best = key, (level, _sign(ddx), _sign(ddy), dist)
    return best if best is not None else (0, 0, 0, -1)


PERCEPTIONS_TABLE = {
    # sobre sí misma
    "health": lambda c, w: c.health,
    "age": lambda c, w: c.age,
    "infected": lambda c, w: c.infected,
    "bitten": lambda c, w: int(c.bite_timer > 0),
    "ammo": lambda c, w: c.ammo,
    "lifespan": lambda c, w: c.lifespan,
    "vision": lambda c, w: c.vision,
    "species": lambda c, w: c.species.name,
    "faction": lambda c, w: c.faction,
    "x": lambda c, w: c.x,
    "y": lambda c, w: c.y,
    "terrain_here": lambda c, w: w.grid.terrain_at(c.x, c.y).name,
    "reserve_here": lambda c, w: w.grid.terrain_at(c.x, c.y).active_reserve,
    "in_shelter": lambda c, w: int(w.grid.terrain_at(c.x, c.y).is_sheltered),
    # sobre el mundo
    "width": lambda c, w: w.grid.width,
    "height": lambda c, w: w.grid.height,
    "tick": lambda c, w: w.tick,
    "total_creatures": lambda c, w: _totals(c, w)[0],
    "total_allies": lambda c, w: _totals(c, w)[1],
    "total_enemies": lambda c, w: _totals(c, w)[2],
    "random": lambda c, w: w.rng.randint(0, 99),
    # sobre lo cercano
    "allies_near": lambda c, w: len(_scan(c, w)[0]),
    "enemies_near": lambda c, w: len(_scan(c, w)[1]),
    "objects_near": lambda c, w: len(_scan(c, w)[2]),
    "ally_dist": lambda c, w: _nearest(c, _scan(c, w)[0])[0],
    "ally_dx": lambda c, w: _nearest(c, _scan(c, w)[0])[1],
    "ally_dy": lambda c, w: _nearest(c, _scan(c, w)[0])[2],
    "enemy_dist": lambda c, w: _nearest(c, _scan(c, w)[1])[0],
    "enemy_dx": lambda c, w: _nearest(c, _scan(c, w)[1])[1],
    "enemy_dy": lambda c, w: _nearest(c, _scan(c, w)[1])[2],
    "enemy_infected": lambda c, w: _enemy_infected(c, w),
    "object_dist": lambda c, w: _nearest(c, _scan(c, w)[2])[0],
    "object_dx": lambda c, w: _nearest(c, _scan(c, w)[2])[1],
    "object_dy": lambda c, w: _nearest(c, _scan(c, w)[2])[2],
    "spore_dist": lambda c, w: _nearest(c, _spore_positions(c, w))[0],
    "spore_dx": lambda c, w: _nearest(c, _spore_positions(c, w))[1],
    "spore_dy": lambda c, w: _nearest(c, _spore_positions(c, w))[2],
    "cover_dist": lambda c, w: _nearest(c, _cover_positions(c, w))[0],
    "cover_dx": lambda c, w: _nearest(c, _cover_positions(c, w))[1],
    "cover_dy": lambda c, w: _nearest(c, _cover_positions(c, w))[2],
    "supply_dist": lambda c, w: _nearest(c, _supply_positions(c, w))[0],
    "supply_dx": lambda c, w: _nearest(c, _supply_positions(c, w))[1],
    "supply_dy": lambda c, w: _nearest(c, _supply_positions(c, w))[2],
    "home_dist": lambda c, w: _nearest(c, _structures(c, w, True))[0],
    "home_dx": lambda c, w: _nearest(c, _structures(c, w, True))[1],
    "home_dy": lambda c, w: _nearest(c, _structures(c, w, True))[2],
    "home_reserve": lambda c, w: _home_reserve(c, w),
    "threat_dist": lambda c, w: _nearest(c, _structures(c, w, False))[0],
    "threat_dx": lambda c, w: _nearest(c, _structures(c, w, False))[1],
    "threat_dy": lambda c, w: _nearest(c, _structures(c, w, False))[2],
    "roars_near": lambda c, w: _roars_heard(c, w)[0],
    "last_roar": lambda c, w: _roars_heard(c, w)[1],
    # sonido dominante (por intensidad percibida): hacia dónde y cómo de fuerte
    "sound_level": lambda c, w: _dominant_sound(c, w)[0],
    "sound_dx": lambda c, w: _dominant_sound(c, w)[1],
    "sound_dy": lambda c, w: _dominant_sound(c, w)[2],
    "sound_dist": lambda c, w: _dominant_sound(c, w)[3],
}
