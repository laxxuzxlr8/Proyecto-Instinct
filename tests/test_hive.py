from world.entities import Terrain, Object, Hive, apply_spores
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def test_hive_es_objeto_con_char_y_radio_por_defecto():
    h = Hive()
    assert isinstance(h, Object)
    assert (h.name, h.char) == ("Hive", "H")
    assert h.reserve == 60 and h.spread_radius == 2


def test_hive_radio_configurable():
    h = Hive(spread_radius=3)
    assert h.spread_radius == 3
    assert h.clone().spread_radius == 3          # el clon conserva el radio (Prototype)


def test_hive_refuerza_las_esporas_de_su_radio():
    w = World(Grid(3, 3, grass))
    Hive(spread_radius=1).project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).spores.reinforced is True   # sembrada y reforzada


def test_hive_siembra_esporas_en_las_adyacentes_no_en_la_suya():
    w = World(Grid(3, 3, grass))
    Hive().project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).spores is not None   # vecina
    assert w.grid.terrain_at(0, 0).spores is not None   # diagonal
    assert w.grid.terrain_at(1, 1).spores is None       # la del propio nido, no


def test_hive_respeta_el_refugio():
    w = World(Grid(3, 3, grass))
    w.grid.terrain_at(0, 1).shelter_projected = True     # casilla cobijada por un refugio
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


def test_hive_deja_de_sembrar_al_morir():
    w = World(Grid(3, 3, grass))
    hive = Hive(); w.grid.cell_at(1, 1).occupant = hive
    w.project_object_fields()
    assert w.grid.terrain_at(0, 1).spores is not None     # sembrada
    w.grid.terrain_at(0, 1).spores = None                 # la limpian
    hive.reserve = 0; w.cull_dead_objects()               # derriban el nido
    w.project_object_fields()                             # recalcula sin él
    assert w.grid.terrain_at(0, 1).spores is None         # ya no la re-siembra
