"""Colores de la interfaz: por nombre de terreno, objeto o facción.

Son datos, no lógica. Un nombre desconocido cae en FALLBACK, para que añadir un
elemento nuevo no rompa el dibujo.
"""
from runtime.noise import SHOOT_LOUDNESS

BACKGROUND = (20, 20, 24)
PANEL = (32, 32, 40)
GRID_LINE = (50, 50, 58)
TEXT = (235, 235, 235)
FALLBACK = (120, 120, 120)

TERRAIN_COLORS = {"Grass": (60, 140, 70), "Asphalt": (55, 55, 62), "Cover": (70, 110, 60),
                  "Spores": (150, 140, 60), "Shelter": (85, 80, 90),
                  "Water": (55, 90, 150)}
OBJECT_COLORS = {"Rock": (70, 70, 75), "Car": (110, 80, 70), "Corpse": (120, 60, 70),
                 "Supplies": (200, 160, 60), "Barricade": (120, 90, 55), "Trap": (140, 120, 95),
                 "Tree": (55, 95, 55), "DeadTree": (95, 80, 60),
                 "Refugio": (70, 150, 140), "Hive": (90, 120, 50)}
FACTION_COLORS = {"cordyceps": (130, 150, 70), "fireflies": (90, 210, 190),
                  "hunters": (200, 110, 60)}


def terrain_color(name):
    return TERRAIN_COLORS.get(name, FALLBACK)


def object_color(name):
    return OBJECT_COLORS.get(name, FALLBACK)


def faction_color(name):
    return FACTION_COLORS.get(name, FALLBACK)


# Paradas de la rampa de calor del visor de ruido: frio (suave) -> caliente (fuerte).
NOISE_HEAT_STOPS = [(40, 110, 200), (70, 180, 80), (235, 205, 55), (220, 55, 45)]


def noise_heat_color(level, ref=SHOOT_LOUDNESS):
    """Color RGBA para pintar la intensidad de ruido de una casilla.

    Normaliza el nivel contra una referencia ABSOLUTA fija (ref = la sonoridad
    maxima del juego), no contra el maximo del frame: asi el mismo color significa
    siempre la misma intensidad entre turnos. Interpola la rampa de calor (azul ->
    verde -> amarillo -> rojo) y sube el alfa con la intensidad (70..150), para que
    el terreno siga viendose debajo del tinte.
    """
    t = max(0.0, min(1.0, level / ref))
    n = len(NOISE_HEAT_STOPS) - 1
    pos = t * n
    i = min(int(pos), n - 1)         # tramo [i, i+1] de la rampa
    f = pos - i                      # fraccion dentro del tramo
    c0, c1 = NOISE_HEAT_STOPS[i], NOISE_HEAT_STOPS[i + 1]
    rgb = tuple(round(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
    alpha = 70 + round(80 * t)
    return (*rgb, alpha)
