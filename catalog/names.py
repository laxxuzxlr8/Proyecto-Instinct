# Percepciones: variables de SOLO LECTURA que el simulador rellena cada turno.
PERCEPTIONS = {
    # sobre sí misma
    "health", "age", "lifespan", "vision", "species", "faction",
    "x", "y", "terrain_here", "reserve_here", "infected", "bitten", "ammo", "in_shelter",
    # sobre el mundo
    "width", "height", "tick",
    "total_creatures", "total_allies", "total_enemies", "random",
    # sobre lo cercano
    "allies_near", "enemies_near", "objects_near",
    "enemy_dist", "enemy_dx", "enemy_dy", "enemy_infected",
    "ally_dist", "ally_dx", "ally_dy",
    "object_dist", "object_dx", "object_dy",
    "spore_dist", "spore_dx", "spore_dy",
    "cover_dist", "cover_dx", "cover_dy",
    "supply_dist", "supply_dx", "supply_dy",
    "home_dist", "home_dx", "home_dy", "home_reserve",
    "threat_dist", "threat_dx", "threat_dy",
    "roars_near", "last_roar",
    "sound_dx", "sound_dy", "sound_dist", "sound_level",
}

# Constantes que devuelve see(x, y): nombre -> valor.
CONSTANT_VALUES = {"NONE": -1, "GROUND": 0, "OBJECT": 1, "ALLY": 2, "ENEMY": 3}
CONSTANTS = set(CONSTANT_VALUES)

# Nombres a los que NO se puede asignar (son de solo lectura).
READONLY_NAMES = PERCEPTIONS | CONSTANTS
