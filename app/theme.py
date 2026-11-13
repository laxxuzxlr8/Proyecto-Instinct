"""Colores de la interfaz: por nombre de terreno, objeto o facción.

Son datos, no lógica. Un nombre desconocido cae en FALLBACK, para que añadir un
elemento nuevo no rompa el dibujo.
"""
BACKGROUND = (20, 20, 24)
PANEL = (32, 32, 40)
GRID_LINE = (50, 50, 58)
TEXT = (235, 235, 235)
FALLBACK = (120, 120, 120)

TERRAIN_COLORS = {"Grass": (60, 140, 70), "Rock": (90, 90, 95)}
OBJECT_COLORS = {"Rock": (70, 70, 75)}
FACTION_COLORS = {"isengard": (170, 60, 50), "fangorn": (70, 120, 180)}


def terrain_color(name):
    return TERRAIN_COLORS.get(name, FALLBACK)


def object_color(name):
    return OBJECT_COLORS.get(name, FALLBACK)


def faction_color(name):
    return FACTION_COLORS.get(name, FALLBACK)
