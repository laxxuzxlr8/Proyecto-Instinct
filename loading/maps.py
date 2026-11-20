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
    def __init__(self, name, rows=None, layers=None):
        self.name = name
        self.rows = rows                 # formato clásico: lista de str (o None)
        self.layers = layers             # formato por capas: dict capa->lista de str (o None)

    @property
    def width(self):
        if self.layers is not None:
            filas = self.layers["terrain"]
            return len(filas[0]) if filas else 0
        return len(self.rows[0]) if self.rows else 0

    @property
    def height(self):
        if self.layers is not None:
            return len(self.layers["terrain"])
        return len(self.rows)

    def build_grid(self, library):
        if self.layers is not None:
            return self._build_grid_layered(library)
        return self._build_grid_classic(library)

    def _build_grid_classic(self, library):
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

    def _build_grid_layered(self, library):
        grid = Grid(self.width, self.height, library.first_terrain.clone)
        for y, row in enumerate(self.layers["terrain"]):           # 1) terreno real por celda
            for x, ch in enumerate(row):
                grid.set_terrain(x, y, library.terrain_by_char[ch].clone())
        for y, row in enumerate(self.layers.get("modifiers", [])): # 2) modificador sobre su terreno real
            for x, ch in enumerate(row):
                if ch != EMPTY_CELL:
                    TERRAIN_MODIFIERS[ch](grid.terrain_at(x, y))
        for y, row in enumerate(self.layers.get("objects", [])):   # 3) objeto sobre su terreno real
            for x, ch in enumerate(row):
                if ch != EMPTY_CELL and grid.terrain_at(x, y).walkable:   # nada de objetos sobre agua u otro suelo no pisable
                    grid.cell_at(x, y).occupant = library.object_by_char[ch].clone()
        return grid


def load_map(text, library, filename="<mapa>"):
    lines = text.splitlines()
    if not lines:
        raise LoadError(filename, None, "mapa vacío")
    name, rest = lines[0], lines[1:]
    primera = next((ln for ln in rest if ln.strip()), None)
    if primera is None:
        raise LoadError(filename, None, "el mapa no tiene filas")
    if primera.strip() in SECTION_MARKERS:
        return _load_layered(name, rest, library, filename)
    return _load_classic(name, rest, library, filename)


def _load_classic(name, rest, library, filename):
    width = len(rest[0])
    for number, row in enumerate(rest, start=2):            # las filas empiezan en la línea 2
        if len(row) != width:
            raise LoadError(filename, number, f"la fila mide {len(row)}, se esperaba {width}")
        for ch in row:
            if (ch not in library.terrain_by_char and ch not in library.object_by_char
                    and ch not in TERRAIN_MODIFIERS):
                raise LoadError(filename, number, f"char desconocido: {ch!r}")
    return MapDef(name, rows=rest)


def _load_layered(name, rest, library, filename):
    secciones = {}                     # capa -> lista de (num_linea, fila)
    actual = None
    for number, raw in enumerate(rest, start=2):
        if not raw.strip():                        # línea en blanco: se ignora
            continue
        etiqueta = raw.strip()
        if etiqueta in SECTION_MARKERS:
            clave = etiqueta[1:-1]                  # 'terrain' / 'objects' / 'modifiers'
            if clave in secciones:
                raise LoadError(filename, number, f"sección repetida: {etiqueta}")
            secciones[clave] = []
            actual = clave
            continue
        if etiqueta.startswith("[") and etiqueta.endswith("]"):
            raise LoadError(filename, number, f"marcador de sección desconocido: {etiqueta}")
        if actual is None:
            raise LoadError(filename, number, "fila fuera de cualquier sección")
        secciones[actual].append((number, raw))

    if "terrain" not in secciones:
        raise LoadError(filename, None, "falta la sección [terrain]")
    if not secciones["terrain"]:
        raise LoadError(filename, None, "la sección [terrain] no tiene filas")

    width = len(secciones["terrain"][0][1])
    height = len(secciones["terrain"])
    vocab = {
        "terrain": set(library.terrain_by_char),
        "objects": set(library.object_by_char) | {EMPTY_CELL},
        "modifiers": set(TERRAIN_MODIFIERS) | {EMPTY_CELL},
    }
    layers = {}
    for clave, filas in secciones.items():
        if len(filas) != height:
            linea = filas[0][0] if filas else None
            raise LoadError(filename, linea,
                            f"la capa [{clave}] tiene {len(filas)} filas, se esperaban {height}")
        rows = []
        for number, row in filas:
            if len(row) != width:
                raise LoadError(filename, number, f"la fila mide {len(row)}, se esperaba {width}")
            for ch in row:
                if ch not in vocab[clave]:
                    if clave == "terrain" and ch == EMPTY_CELL:
                        raise LoadError(filename, number,
                                        "en [terrain] el terreno es obligatorio: '-' no vale")
                    raise LoadError(filename, number, f"char no válido en [{clave}]: {ch!r}")
            rows.append(row)
        layers[clave] = rows
    return MapDef(name, layers=layers)
