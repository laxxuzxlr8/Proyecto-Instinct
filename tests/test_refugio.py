from pathlib import Path

from world.entities import Terrain, Object, Refugio, Creature
from world.grid import Grid
from world.world import World
from language.compiler import compile_creature
from runtime.interpreter import run_turn
from runtime.turn_context import TurnContext


def grass():
    return Terrain("Grass", ".", 100, 2)


def test_object_base_no_proyecta_campo():
    w = World(Grid(3, 3, grass))
    Object("Rock", "#", 100).project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 1).shelter_projected is False
    assert w.grid.terrain_at(1, 1).shelter_projected is False


def test_refugio_project_field_marca_las_adyacentes_no_la_suya():
    w = World(Grid(3, 3, grass))
    Refugio().project_field(w, 1, 1)
    assert w.grid.terrain_at(0, 0).shelter_projected is True   # diagonal
    assert w.grid.terrain_at(1, 0).shelter_projected is True   # vecina ortogonal
    assert w.grid.terrain_at(1, 1).shelter_projected is False  # la del propio refugio, no


def _bicho(faction, health=40):
    src = (f"creature C\nfaction {faction}\nhealth {health}\nvision 3\nlifespan 400\n"
           "start:\nwait(1)\n")
    c = Creature(compile_creature(src)); c.health = health - 10   # herido
    return c


def _refugio_con(w, x, y, reserve=300):
    r = Refugio(); r.reserve = reserve
    w.grid.cell_at(x, y).occupant = r
    return r


def test_refugio_cura_aliado_y_gasta_provisiones():
    w = World(Grid(3, 1, grass))
    r = _refugio_con(w, 1, 0, reserve=300)
    ff = _bicho("fireflies", 40)          # vida 30 (herido)
    w.add_creature(ff, 0, 0)              # adyacente al refugio
    r.on_tick(w, 1, 0)
    assert ff.health == 30 + Refugio.HEAL            # curó +3
    assert r.reserve == 300 - Refugio.RATION_UPKEEP  # gastó el upkeep


def test_refugio_no_sobrecura_y_no_gasta_si_estan_a_tope():
    w = World(Grid(3, 1, grass))
    r = _refugio_con(w, 1, 0, reserve=300)
    ff = _bicho("fireflies", 40); ff.health = 40     # a tope
    w.add_creature(ff, 0, 0)
    r.on_tick(w, 1, 0)
    assert ff.health == 40                           # no sobrecura
    assert r.reserve == 300                          # no gasta si no curó a nadie


def test_refugio_sin_comida_no_cura():
    w = World(Grid(3, 1, grass))
    r = _refugio_con(w, 1, 0, reserve=Refugio.BASE_LIFE)   # justo en el suelo
    ff = _bicho("fireflies", 40)          # vida 30
    w.add_creature(ff, 0, 0)
    r.on_tick(w, 1, 0)
    assert ff.health == 30                           # sin provisiones, no cura
    assert r.reserve == Refugio.BASE_LIFE            # no baja del suelo


def test_refugio_la_cura_no_baja_del_suelo():
    w = World(Grid(3, 1, grass))
    r = _refugio_con(w, 1, 0, reserve=Refugio.BASE_LIFE + 2)   # 62: queda poquísima comida
    ff = _bicho("fireflies", 40)          # vida 30
    w.add_creature(ff, 0, 0)
    r.on_tick(w, 1, 0)
    assert ff.health == 33                           # alcanzó a curar una vez
    assert r.reserve == Refugio.BASE_LIFE            # floor: 62-3 -> 60, no 59


def test_refugio_solo_cura_a_los_suyos():
    w = World(Grid(3, 1, grass))
    r = _refugio_con(w, 1, 0, reserve=300)
    hunter = _bicho("hunters", 40)        # vida 30, no es firefly
    w.add_creature(hunter, 0, 0)
    r.on_tick(w, 1, 0)
    assert hunter.health == 30                       # no cura a otras facciones
    assert r.reserve == 300                          # ni gasta


def test_refugio_es_objeto_con_char_y_radio():
    r = Refugio()
    assert isinstance(r, Object)
    assert (r.name, r.char) == ("Refugio", "R")
    assert r.reserve == 80 and Refugio.SHELTER_RADIUS == 1


def test_proyecta_shelter_en_las_adyacentes_no_en_la_suya():
    w = World(Grid(5, 5, grass))
    w.grid.cell_at(2, 2).occupant = Refugio()
    w.project_object_fields()
    assert w.grid.terrain_at(2, 1).is_sheltered is True      # vecina
    assert w.grid.terrain_at(1, 1).is_sheltered is True      # diagonal
    assert w.grid.terrain_at(2, 2).is_sheltered is False     # la del refugio (la ocupa él)
    assert w.grid.terrain_at(0, 0).is_sheltered is False     # fuera del radio


def test_refugio_radio_configurable():
    r = Refugio(shelter_radius=2)
    assert r.shelter_radius == 2
    assert r.clone().shelter_radius == 2          # el clon conserva el radio (Prototype)


def test_proyecta_shelter_hasta_el_radio_declarado():
    w = World(Grid(7, 7, grass))
    w.grid.cell_at(3, 3).occupant = Refugio(shelter_radius=2)
    w.project_object_fields()
    assert w.grid.terrain_at(3, 1).is_sheltered is True       # a 2 de distancia: cobijada
    assert w.grid.terrain_at(3, 0).is_sheltered is False      # a 3: fuera del radio


def test_destruir_el_refugio_apaga_su_zona():
    w = World(Grid(3, 3, grass))
    refu = Refugio(); w.grid.cell_at(1, 1).occupant = refu
    w.project_object_fields()
    assert w.grid.terrain_at(0, 1).is_sheltered is True
    refu.reserve = 0; w.cull_dead_objects()                  # lo retiran
    w.project_object_fields()                                      # recalcula sin él
    assert w.grid.terrain_at(0, 1).is_sheltered is False


def test_dos_refugios_solapados():
    w = World(Grid(5, 1, grass))
    a = Refugio(); b = Refugio()
    w.grid.cell_at(1, 0).occupant = a
    w.grid.cell_at(3, 0).occupant = b
    w.project_object_fields()
    assert w.grid.terrain_at(2, 0).is_sheltered is True      # adyacente a los dos
    a.reserve = 0; w.cull_dead_objects(); w.project_object_fields()
    assert w.grid.terrain_at(2, 0).is_sheltered is True      # b la sigue cubriendo


def _run(w, c):
    run_turn(c.species.program, c, TurnContext(c, w))


def _refugee(w, x, y):
    src = Path(__file__).parent.joinpath("fixtures", "refugee.ins").read_text(encoding="utf-8")
    c = Creature(compile_creature(src))
    w.add_creature(c, x, y)
    return c


def test_e2e_firefly_solo_cria_en_refugio():
    # Fuera de refugio: no cría (in_shelter == 0 -> wait).
    w = World(Grid(3, 3, grass))
    fuera = _refugee(w, 0, 0)
    _run(w, fuera)
    assert len(w.creatures) == 1
    # Dentro de refugio: el Refugio en (1,2) hace sheltered la (1,1); el firefly
    # ahí cría hacia (2,1), que está libre (el Refugio ocupa (1,2)).
    w2 = World(Grid(3, 3, grass))
    w2.grid.cell_at(1, 2).occupant = Refugio()
    w2.project_object_fields()
    dentro = _refugee(w2, 1, 1)             # (1,1) es adyacente a (1,2): sheltered
    assert w2.grid.terrain_at(1, 1).is_sheltered is True
    _run(w2, dentro)
    assert len(w2.creatures) == 2           # nació una cría
    assert w2.grid.occupant_at(2, 1) is not None   # la cría, en la casilla libre
