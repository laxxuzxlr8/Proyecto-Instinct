import pytest

from language.compiler import compile_creature
from language.errors import Location, InstinctRuntimeError
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from catalog.registry import ACTIONS
from runtime.noise import SHOOT_LOUDNESS

L = Location(1, 1)
SHOOT = ACTIONS["shoot"]


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Marksman", faction="hunters", vision=4):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision {vision}\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def enemy(name="E"):
    return Creature(spec(name=name, faction="fangorn"))


def make(w=9, h=9):
    world = World(Grid(w, h, grass))
    me = Creature(spec())
    world.add_creature(me, 2, 4)
    me.ammo = 5
    return world, me


def test_shoot_impacta_al_primero_y_se_detiene():
    w, me = make()
    near, far = enemy("near"), enemy("far")
    w.add_creature(near, 4, 4)
    w.add_creature(far, 6, 4)
    SHOOT.apply(me, w, [1, 0, 20], L)
    assert near.health == 60        # 80 - 20
    assert far.health == 80         # la bala paro en el primero


def test_shoot_bala_perdida_no_impacta_pero_gasta_municion():
    w, me = make()
    assert SHOOT.apply(me, w, [1, 0, 20], L) is True   # nadie en la linea
    assert me.ammo == 4


def test_shoot_gasta_exactamente_una_municion():
    w, me = make()
    w.add_creature(enemy(), 4, 4)
    SHOOT.apply(me, w, [1, 0, 5], L)
    assert me.ammo == 4


def test_shoot_sin_municion_no_dispara_pero_consume_turno():
    w, me = make()
    me.ammo = 0
    e = enemy()
    w.add_creature(e, 4, 4)
    assert SHOOT.apply(me, w, [1, 0, 20], L) is True
    assert e.health == 80           # no le llego la bala
    assert me.ammo == 0             # no gasto
    assert w.sounds_current == []   # gatillo en seco: silencioso


def test_shoot_0_0_no_dispara_ni_gasta_ni_suena():
    w, me = make()
    assert SHOOT.apply(me, w, [0, 0, 20], L) is True
    assert me.ammo == 5
    assert w.sounds_current == []


def test_shoot_emite_sonido_shoot_loudness_15_solo_al_disparar():
    w, me = make()
    SHOOT.apply(me, w, [1, 0, 20], L)
    assert w.sounds_current == [(2, 4, SHOOT_LOUDNESS, "", "shoot")]
    assert SHOOT_LOUDNESS == 15


def test_shoot_atraviesa_cover_y_acierta_al_oculto():
    w, me = make()
    w.grid.set_terrain(4, 4, Terrain("Cover", '"', 100, 0, conceals=True))
    e = enemy()
    w.add_creature(e, 4, 4)
    SHOOT.apply(me, w, [1, 0, 20], L)
    assert e.health == 60           # conceals no frena la bala


def test_shoot_impacta_objeto_y_le_quita_reserva():
    w, me = make()
    rock = Object("Rock", "#", 100)
    w.grid.cell_at(4, 4).occupant = rock
    SHOOT.apply(me, w, [1, 0, 25], L)
    assert rock.reserve == 75


def test_shoot_valida_direccion_y_tipo():
    w, me = make()
    with pytest.raises(InstinctRuntimeError):
        SHOOT.apply(me, w, [2, 0, 5], L)      # direccion fuera de rango
    with pytest.raises(InstinctRuntimeError):
        SHOOT.apply(me, w, [1, 0, "x"], L)    # texto donde se espera numero


def test_fixture_shooter_dispara_de_extremo_a_extremo():
    # de la fuente .ins a la ejecucion por el interprete: compila, coloca,
    # corre un turno y el programa ejecuta su propio shoot(1, 0, 20)
    from pathlib import Path
    from runtime.interpreter import run_turn
    from runtime.turn_context import TurnContext

    src = Path(__file__).parent.joinpath("fixtures", "shooter.ins").read_text(encoding="utf-8")
    species = compile_creature(src)
    assert species.ammo == 3

    w = World(Grid(9, 9, grass))
    me = Creature(species)
    w.add_creature(me, 2, 4)
    target = enemy()
    w.add_creature(target, 4, 4)

    run_turn(me.species.program, me, TurnContext(me, w))

    assert target.health == 60      # 80 - 20, disparo ejecutado desde la fuente
    assert me.ammo == 2             # gasto exactamente una bala
    assert w.sounds_current == [(2, 4, SHOOT_LOUDNESS, "", "shoot")]
