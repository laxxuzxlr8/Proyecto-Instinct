"""Lectura de mapas (.map) y construcción de la grilla.

La primera línea es el nombre; cada línea siguiente es una fila de caracteres,
todas del mismo ancho. Cada char es el de un terreno o el de un objeto; si es de
un objeto, la casilla lleva ese objeto sobre el primer terreno declarado.
"""
from world.grid import Grid
from world.entities import TERRAIN_MODIFIERS
from loading.errors import LoadError


EMPTY_CELL = "-"                                   # "aquí no hay nada" en las capas de objetos/modificadores
SECTION_MARKERS = ("[terrain]", "[objects]", "[modifiers]")


class MapDef:
    def __init__(self, name, rows):
        self.name = name
        self.rows = rows                 # lista de str, todas del mismo ancho

    @property
    def width(self):
        return len(self.rows[0]) if self.rows else 0

    @property
    def height(self):
        return len(self.rows)

    def build_grid(self, library):
        base = library.first_terrain                        # primer terreno declarado
        grid = Grid(self.width, self.height, base.clone)    # cada celda nace con terreno fresco
        for y, row in enumerate(self.rows):
            for x, ch in enumerate(row):
                terrain = library.terrain_by_char.get(ch)
                if terrain is not None:
                    grid.set_terrain(x, y, terrain.clone())
                elif ch in TERRAIN_MODIFIERS:               # char-modificador: suelo por defecto + efecto
                    suelo = base.clone()
                    TERRAIN_MODIFIERS[ch](suelo)
                    grid.set_terrain(x, y, suelo)
                else:
                    grid.cell_at(x, y).occupant = library.object_by_char[ch].clone()
        return grid


def load_map(text, library, filename="<mapa>"):
    lines = text.splitlines()
    if not lines:
        raise LoadError(filename, None, "mapa vacío")
    name, rows = lines[0], lines[1:]
    if not rows:
        raise LoadError(filename, None, "el mapa no tiene filas")
    width = len(rows[0])
    for number, row in enumerate(rows, start=2):            # las filas empiezan en la línea 2
        if len(row) != width:
            raise LoadError(filename, number, f"la fila mide {len(row)}, se esperaba {width}")
        for ch in row:
            if (ch not in library.terrain_by_char and ch not in library.object_by_char
                    and ch not in TERRAIN_MODIFIERS):
                raise LoadError(filename, number, f"char desconocido: {ch!r}")
    return MapDef(name, rows)
