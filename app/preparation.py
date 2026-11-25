"""Fase de preparación: elegir mapa y especie, y colocar o quitar criaturas.

Es lógica pura, sin pygame: la interfaz solo llama a estos métodos. Las reglas
de colocación se apoyan en grid.is_free, que ya exige casilla dentro del mapa,
terreno pisable y sin ocupante.
"""
from world.world import World
from world.entities import Creature


def panel_entries(library):
    """Filas del panel de preparación, agrupadas para mostrarlas: un título
    'CRIATURAS', cada facción (en orden alfabético) con sus criaturas (también
    alfabéticas), y un título 'MAPAS' con los mapas (alfabéticos).

    Cada criatura/mapa lleva su índice REAL en la librería (lib_index), así el
    orden de la vista no afecta a la selección: un clic en una fila sigue
    eligiendo la especie/mapa correctos.
    """
    especies = list(enumerate(library.species))            # (lib_index, species)
    entries = [("title", "CRIATURAS")]
    for faccion in sorted({sp.faction for _, sp in especies}):
        entries.append(("faction", faccion))
        for idx, sp in sorted((p for p in especies if p[1].faction == faccion),
                              key=lambda p: p[1].name):
            entries.append(("species", idx, sp.name))
    entries.append(("title", "MAPAS"))
    for idx, mp in sorted(enumerate(library.maps), key=lambda p: p[1].name):
        entries.append(("map", idx, mp.name))
    return entries


class Preparation:
    def __init__(self, library):
        self.library = library
        self.map_index = 0
        self.species_index = None            # ninguna criatura activa al iniciar
        self._build_world()

    def _build_world(self):
        map_def = self.library.maps[self.map_index]
        self.world = World(map_def.build_grid(self.library))

    def select_map(self, index):
        self.map_index = index
        self._build_world()                      # mapa nuevo => mundo fresco, sin criaturas

    def select_species(self, index):
        self.species_index = index

    @property
    def selected_species(self):
        if self.species_index is None:
            return None
        return self.library.species[self.species_index]

    def place_at(self, x, y):
        especie = self.selected_species
        if especie is not None and self.world.grid.is_free(x, y):
            self.world.add_creature(Creature(especie), x, y)
            return True
        return False

    def remove_at(self, x, y):
        occupant = self.world.grid.occupant_at(x, y)
        if occupant in self.world.creatures:
            self.world.remove_creature(occupant)
            return True
        return False
