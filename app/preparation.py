"""Fase de preparación: elegir mapa y especie, y colocar o quitar criaturas.

Es lógica pura, sin pygame: la interfaz solo llama a estos métodos. Las reglas
de colocación se apoyan en grid.is_free, que ya exige casilla dentro del mapa,
terreno pisable y sin ocupante.
"""
from world.world import World
from world.entities import Creature


class Preparation:
    def __init__(self, library):
        self.library = library
        self.map_index = 0
        self.species_index = 0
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
        return self.library.species[self.species_index]

    def place_at(self, x, y):
        if self.world.grid.is_free(x, y):
            self.world.add_creature(Creature(self.selected_species), x, y)
            return True
        return False

    def remove_at(self, x, y):
        occupant = self.world.grid.occupant_at(x, y)
        if occupant in self.world.creatures:
            self.world.remove_creature(occupant)
            return True
        return False
