import pytest

from world.entities import Terrain, Object
from world.grid import Grid
from loading.errors import LoadError
from loading.maps import MapDef, load_map


class FakeLibrary:
    """Lo mínimo que load_map y build_grid necesitan de una Library."""
    def __init__(self, terrains, objects):
        self.terrains = terrains
        self.terrain_by_char = {t.char: t for t in terrains}
        self.object_by_char = {o.char: o for o in objects}

    @property
    def first_terrain(self):
        return self.terrains[0]


def lib():
    return FakeLibrary([Terrain("Grass", ".", 100, 2)], [Object("Rock", "#", 100)])


MAP = "Plain\n...\n.#.\n...\n"


def test_build_grid_da_under_a_las_esporas_del_mapa():
    from world.entities import Spores
    library = FakeLibrary([Terrain("Asphalt", ",", 100, 0), Spores("Spores", "*", 100, 5)], [])
    grid = MapDef("m", [",*", ",,"]).build_grid(library)
    esporas = grid.terrain_at(1, 0)
    assert isinstance(esporas, Spores)
    assert esporas.under is not None and esporas.under.name == "Asphalt"


def test_load_map_valido():
    m = load_map(MAP, lib())
    assert isinstance(m, MapDef)
    assert m.name == "Plain"
    assert m.width == 3 and m.height == 3


def test_build_grid_coloca_terreno_y_objeto():
    g = load_map(MAP, lib()).build_grid(lib())
    assert isinstance(g, Grid)
    assert g.terrain_at(0, 0).name == "Grass"
    assert g.occupant_at(1, 1).name == "Rock"       # '#': objeto sobre el primer terreno
    assert g.terrain_at(1, 1).name == "Grass"


def test_celdas_son_frescas_e_independientes():
    g = load_map("P\n..\n", lib()).build_grid(lib())
    g.terrain_at(0, 0).damage(50)
    assert g.terrain_at(0, 0).reserve == 50
    assert g.terrain_at(1, 0).reserve == 100        # instancia distinta


def test_filas_de_distinto_largo():
    with pytest.raises(LoadError):
        load_map("P\n...\n..\n", lib())


def test_char_desconocido():
    with pytest.raises(LoadError):
        load_map("P\n.x.\n", lib())
