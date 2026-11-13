"""La rejilla 2D del mundo: casillas con terreno y, como mucho, un ocupante."""
from dataclasses import dataclass

from world.entities import Terrain, Creature


@dataclass
class Cell:
    terrain: Terrain
    occupant: object = None    # Object | Creature | None


class Grid:
    def __init__(self, width, height, terrain_factory):
        self.width = width
        self.height = height
        # terrain_factory() da un terreno FRESCO por casilla (instancia por celda)
        self.cells = [[Cell(terrain_factory()) for _ in range(width)]
                      for _ in range(height)]

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def cell_at(self, x, y):
        return self.cells[y][x]

    def terrain_at(self, x, y):
        return self.cells[y][x].terrain

    def set_terrain(self, x, y, terrain):
        self.cells[y][x].terrain = terrain

    def occupant_at(self, x, y):
        return self.cells[y][x].occupant

    def is_hidden(self, x, y):
        """True si la casilla tiene un ocupante oculto de la vista por el terreno (Cover)."""
        return self.occupant_at(x, y) is not None and self.terrain_at(x, y).conceals

    def is_free(self, x, y):
        if not self.in_bounds(x, y):
            return False
        cell = self.cells[y][x]
        return cell.terrain.walkable and cell.occupant is None

    def place(self, entity, x, y):
        if not self.in_bounds(x, y):
            raise ValueError(f"({x}, {y}) is out of bounds")
        cell = self.cells[y][x]
        if cell.occupant is not None:
            raise ValueError(f"({x}, {y}) is already occupied")
        if not cell.terrain.walkable:
            raise ValueError(f"({x}, {y}) terrain is not walkable")
        cell.occupant = entity
        if isinstance(entity, Creature):
            entity.x = x
            entity.y = y

    def remove(self, x, y):
        cell = self.cells[y][x]
        entity = cell.occupant
        cell.occupant = None
        if isinstance(entity, Creature):
            entity.x = None
            entity.y = None
        return entity
