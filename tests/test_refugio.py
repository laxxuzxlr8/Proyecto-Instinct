from world.entities import Terrain, Object, Refugio
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def test_refugio_es_objeto_con_char_y_radio():
    r = Refugio()
    assert isinstance(r, Object)
    assert (r.name, r.char) == ("Refugio", "R")
    assert r.reserve == 80 and Refugio.SHELTER_RADIUS == 1


def test_proyecta_shelter_en_las_adyacentes_no_en_la_suya():
    w = World(Grid(5, 5, grass))
    w.grid.cell_at(2, 2).occupant = Refugio()
    w.project_shelter()
    assert w.grid.terrain_at(2, 1).is_sheltered is True      # vecina
    assert w.grid.terrain_at(1, 1).is_sheltered is True      # diagonal
    assert w.grid.terrain_at(2, 2).is_sheltered is False     # la del refugio (la ocupa él)
    assert w.grid.terrain_at(0, 0).is_sheltered is False     # fuera del radio


def test_destruir_el_refugio_apaga_su_zona():
    w = World(Grid(3, 3, grass))
    refu = Refugio(); w.grid.cell_at(1, 1).occupant = refu
    w.project_shelter()
    assert w.grid.terrain_at(0, 1).is_sheltered is True
    refu.reserve = 0; w.cull_dead_objects()                  # lo retiran
    w.project_shelter()                                      # recalcula sin él
    assert w.grid.terrain_at(0, 1).is_sheltered is False


def test_dos_refugios_solapados():
    w = World(Grid(5, 1, grass))
    a = Refugio(); b = Refugio()
    w.grid.cell_at(1, 0).occupant = a
    w.grid.cell_at(3, 0).occupant = b
    w.project_shelter()
    assert w.grid.terrain_at(2, 0).is_sheltered is True      # adyacente a los dos
    a.reserve = 0; w.cull_dead_objects(); w.project_shelter()
    assert w.grid.terrain_at(2, 0).is_sheltered is True      # b la sigue cubriendo
