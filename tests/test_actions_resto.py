from pathlib import Path

import pytest

from language.compiler import compile_creature
from language.errors import Location, InstinctRuntimeError
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from catalog.registry import ACTIONS
from runtime.simulation import Simulation

L = Location(1, 1)
REPRODUCE, ROAR, SAY, WAIT, BUILD, CONSUME = (
    ACTIONS["reproduce"], ACTIONS["roar"], ACTIONS["say"], ACTIONS["wait"],
    ACTIONS["build"], ACTIONS["consume"])


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard"):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision 4\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    world = World(Grid(5, 5, grass))
    me = Creature(spec())
    world.add_creature(me, 2, 2)
    return world, me


def test_reproduce_crea_cria_de_la_misma_especie():
    w, me = make()
    me.variables["home_x"] = 2          # la madre recuerda algo
    assert REPRODUCE.apply(me, w, [1, 0, 30], L) is True
    assert me.health == 50              # la madre perdió 30
    child = w.grid.occupant_at(3, 2)
    assert child is not None and child in w.creatures
    assert child.species is me.species
    assert child.health == 30
    assert child.variables == {}        # la cría NO hereda nada
    assert child.age == 0 and child.pc == 0


def test_reproduce_aborta_si_la_casilla_esta_ocupada():
    w, me = make()
    w.grid.cell_at(3, 2).occupant = Object("Rock", "#", 100)
    assert REPRODUCE.apply(me, w, [1, 0, 30], L) is True   # consume turno igual
    assert me.health == 80                                  # no perdió vida
    assert len(w.creatures) == 1                            # no nació nadie


def test_reproduce_aborta_si_no_le_sobra_vida():
    w, me = make()
    me.health = 30
    REPRODUCE.apply(me, w, [1, 0, 30], L)   # exige vida > 30, tiene 30
    assert me.health == 30
    assert w.grid.occupant_at(3, 2) is None


def test_roar_registra_el_rugido_y_consume_turno():
    w, me = make()
    assert ROAR.apply(me, w, ["AWOOO"], L) is True
    assert w.sounds_current == [(2, 2, 8, "AWOOO", "roar")]


def test_say_loguea_y_no_consume_turno():
    w, me = make()
    assert SAY.apply(me, w, ["hola"], L) is False
    assert w.log == [("Uruk", "hola")]


def test_wait_deja_turnos_de_sueno():
    w, me = make()
    assert WAIT.apply(me, w, [3], L) is True
    assert me.asleep_turns == 2          # duerme los 2 siguientes


def test_wait_menor_que_uno_cuenta_como_uno():
    w, me = make()
    WAIT.apply(me, w, [0], L)
    assert me.asleep_turns == 0          # como wait(1): 0 turnos extra


def test_wait_texto_es_error():
    w, me = make()
    with pytest.raises(InstinctRuntimeError):
        WAIT.apply(me, w, ["luego"], L)


def test_build_levanta_una_barricada_y_gasta_vida():
    from world.entities import Barricade
    w, me = make()
    assert BUILD.apply(me, w, [1, 0, 20], L) is True
    assert me.health == 60                      # 80 - 20
    occ = w.grid.occupant_at(3, 2)
    assert isinstance(occ, Barricade) and occ.reserve == 20


def test_build_aborta_si_la_casilla_esta_ocupada():
    w, me = make()
    w.grid.cell_at(3, 2).occupant = Object("Rock", "#", 100)
    assert BUILD.apply(me, w, [1, 0, 20], L) is True   # consume turno igual
    assert me.health == 80                              # no gastó vida
    assert w.grid.occupant_at(3, 2).name == "Rock"      # el Rock sigue, no lo pisó una Barricade


def test_build_aborta_si_no_le_sobra_vida():
    w, me = make()
    me.health = 20
    BUILD.apply(me, w, [1, 0, 20], L)           # exige vida > 20, tiene 20
    assert me.health == 20
    assert w.grid.occupant_at(3, 2) is None


def test_build_valida_direccion():
    w, me = make()
    with pytest.raises(InstinctRuntimeError):
        BUILD.apply(me, w, [2, 0, 20], L)       # 2 no es dirección válida


def test_consume_sobre_supplies_cura_y_las_agota():
    w, me = make()
    me.health = 50
    w.grid.cell_at(3, 2).occupant = Object("Supplies", "$", 30)
    CONSUME.apply(me, w, [1, 0, 30, 10], L)     # golpea 30, cura 10
    assert me.health == 60
    assert w.grid.occupant_at(3, 2).reserve == 0
    w.cull_dead_objects()
    assert w.grid.occupant_at(3, 2) is None      # agotadas: desaparecen


def test_fixture_builder_construye_una_barricada_al_ejecutarse():
    from world.entities import Barricade
    text = Path("tests/fixtures/builder.ins").read_text(encoding="utf-8")
    sp = compile_creature(text)
    w = World(Grid(5, 5, grass))
    me = Creature(sp)
    w.add_creature(me, 2, 2)
    Simulation(w).run_tick()                # un turno: ejecuta build(1,0,20)
    occ = w.grid.occupant_at(3, 2)
    assert isinstance(occ, Barricade) and occ.reserve == 20
    assert me.health == 59                  # 80 - 20 (build) - 1 (envejecimiento del cierre de tick)
