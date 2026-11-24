"""Tests de cota del balance de esporas: que la contaminación quede acotada a una
fuente viva (el Hive) y se reseque sola cuando esta muere, sin inundar el mapa."""
from world.entities import Terrain, Hive, apply_spores
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def test_project_object_fields_apaga_reinforced_sin_fuente():
    w = World(Grid(3, 3, grass))
    apply_spores(w.grid.terrain_at(0, 0))
    w.grid.terrain_at(0, 0).spores.reinforced = True   # como si una fuente la hubiera reforzado
    w.project_object_fields()                          # no hay Hive: debe quedar apagada
    assert w.grid.terrain_at(0, 0).spores.reinforced is False
