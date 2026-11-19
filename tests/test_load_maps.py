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


def test_mapa_con_char_modificador_contamina_el_suelo_por_defecto():
    from world.entities import SporeContamination
    library = FakeLibrary([Terrain("Asphalt", ",", 100, 0)], [])
    mapdef = load_map("Uno\n,*\n,,", library)
    grid = mapdef.build_grid(library)
    celda = grid.terrain_at(1, 0)
    assert celda.name == "Asphalt" and isinstance(celda.spores, SporeContamination)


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


def test_arbol_colocado_en_el_mapa_bloquea_el_paso():
    library = FakeLibrary([Terrain("Grass", ".", 100, 2)],
                          [Object("Tree", "T", 40)])
    grid = load_map("Bosque\n.T.\n...", library).build_grid(library)
    assert grid.occupant_at(1, 0).name == "Tree"     # 'T' coloca el árbol
    assert grid.is_free(1, 0) is False               # ocupada: bloquea el paso
    assert grid.is_free(0, 0) is True                # casilla libre contigua


def test_mapa_con_refugio_proyecta_shelter():
    from world.entities import Refugio
    from world.world import World
    library = FakeLibrary([Terrain("Grass", ".", 100, 2)], [Refugio()])
    mapdef = load_map("Base\n...\n.R.\n...\n", library)
    grid = mapdef.build_grid(library)
    assert isinstance(grid.cell_at(1, 1).occupant, Refugio)
    w = World(grid)                              # __init__ ya proyecta una vez
    assert w.grid.terrain_at(0, 1).shelter_projected is True   # vecina del refugio
    assert w.grid.terrain_at(1, 1).shelter_projected is False  # la del propio refugio


def test_mapa_con_hive_siembra_esporas():
    from world.entities import Hive
    from world.world import World
    library = FakeLibrary([Terrain("Grass", ".", 100, 2)], [Hive()])
    mapdef = load_map("Base\n...\n.H.\n...\n", library)
    grid = mapdef.build_grid(library)
    assert isinstance(grid.cell_at(1, 1).occupant, Hive)
    w = World(grid)                              # __init__ ya proyecta una vez
    assert w.grid.terrain_at(0, 1).spores is not None   # vecina sembrada
    assert w.grid.terrain_at(1, 1).spores is None       # la del propio nido, no
