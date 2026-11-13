import pytest

from language.compiler import compile_creature
from language.errors import Location, InstinctRuntimeError
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from catalog.registry import ACTIONS

L = Location(1, 1)
MOVE, ATTACK, CONSUME = ACTIONS["move"], ACTIONS["attack"], ACTIONS["consume"]


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard"):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision 4\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make(w=7, h=7):
    world = World(Grid(w, h, grass))
    me = Creature(spec())
    world.add_creature(me, 3, 3)
    return world, me


def test_move_avanza_varias_casillas_y_consume_turno():
    w, me = make()
    assert MOVE.apply(me, w, [1, 0, 2], L) is True
    assert (me.x, me.y) == (5, 3)
    assert w.grid.occupant_at(5, 3) is me and w.grid.occupant_at(3, 3) is None


def test_move_se_detiene_antes_del_obstaculo():
    w, me = make()
    w.grid.cell_at(5, 3).occupant = Object("Rock", "#", 100)
    MOVE.apply(me, w, [1, 0, 3], L)      # avanzaría a 4, 5(rock) -> para en 4
    assert (me.x, me.y) == (4, 3)


def test_move_direccion_fuera_de_rango_es_error():
    w, me = make()
    with pytest.raises(InstinctRuntimeError):
        MOVE.apply(me, w, [2, 0, 1], L)


def test_move_texto_donde_se_espera_numero_es_error():
    w, me = make()
    with pytest.raises(InstinctRuntimeError):
        MOVE.apply(me, w, [1, 0, "rapido"], L)


def test_attack_a_criatura_le_quita_vida():
    w, me = make()
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 4, 3)
    assert ATTACK.apply(me, w, [1, 0, 12], L) is True
    assert enemy.health == 68


def test_attack_mata_en_el_acto_si_la_vida_llega_a_cero():
    w, me = make()
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 4, 3)
    ATTACK.apply(me, w, [1, 0, 999], L)
    assert enemy not in w.creatures
    assert w.grid.occupant_at(4, 3) is None


def test_attack_0_0_golpea_el_terreno_propio():
    w, me = make()
    ATTACK.apply(me, w, [0, 0, 30], L)
    assert w.grid.terrain_at(3, 3).reserve == 70


def test_attack_a_objeto_le_quita_reserva():
    w, me = make()
    rock = Object("Rock", "#", 100)
    w.grid.cell_at(4, 3).occupant = rock
    ATTACK.apply(me, w, [1, 0, 25], L)
    assert rock.reserve == 75


def test_attack_fuera_de_mapa_no_hace_nada_pero_consume_turno():
    w = World(Grid(7, 7, grass))
    me = Creature(spec())
    w.add_creature(me, 0, 3)
    assert ATTACK.apply(me, w, [-1, 0, 10], L) is True   # (-1,3) fuera de mapa


def test_consume_daña_y_cura():
    w, me = make()
    me.health = 50
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 4, 3)
    CONSUME.apply(me, w, [1, 0, 15, 15], L)
    assert enemy.health == 65
    assert me.health == 65
