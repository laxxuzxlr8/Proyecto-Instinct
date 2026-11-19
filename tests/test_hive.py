from world.entities import Terrain, Object, Hive, apply_spores
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def test_hive_es_objeto_con_char_y_radio():
    h = Hive()
    assert isinstance(h, Object)
    assert (h.name, h.char) == ("Hive", "H")
    assert h.reserve == 60 and Hive.SPREAD_RADIUS == 1


def test_hive_siembra_esporas_en_las_adyacentes_no_en_la_suya():
    w = World(Grid(3, 3, grass))
    Hive().project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).spores is not None   # vecina
    assert w.grid.terrain_at(0, 0).spores is not None   # diagonal
    assert w.grid.terrain_at(1, 1).spores is None       # la del propio nido, no


def test_hive_respeta_el_refugio():
    w = World(Grid(3, 3, grass))
    w.grid.terrain_at(0, 1).is_shelter = True            # casilla inmune
    Hive().project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).spores is None        # no la siembra


def test_hive_no_pisa_esporas_existentes():
    w = World(Grid(3, 3, grass))
    apply_spores(w.grid.terrain_at(0, 1))
    previas = w.grid.terrain_at(0, 1).spores
    w.grid.terrain_at(0, 1).spores.density = 20          # densidad ya mermada
    Hive().project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).spores is previas     # mismo componente
    assert w.grid.terrain_at(0, 1).spores.density == 20  # no la reinicia
