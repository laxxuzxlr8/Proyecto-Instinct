import pytest

from language.compiler import compile_creature
from language.errors import Location, InstinctRuntimeError
from world.entities import Terrain, Creature
from world.grid import Grid
from world.world import World
from runtime.turn_context import TurnContext

L = Location(1, 1)


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard"):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision 4\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    w = World(Grid(5, 5, grass))
    me = Creature(spec())
    w.add_creature(me, 2, 2)
    return TurnContext(me, w), me, w


def test_get_variable_resuelve_constante():
    ctx, me, w = make()
    assert ctx.get_variable("ENEMY", L) == 3


def test_get_variable_resuelve_percepcion():
    ctx, me, w = make()
    assert ctx.get_variable("health", L) == 80
    assert ctx.get_variable("x", L) == 2


def test_get_variable_lee_variable_propia():
    ctx, me, w = make()
    me.variables["home_x"] = 7
    assert ctx.get_variable("home_x", L) == 7


def test_get_variable_no_asignada_es_error():
    ctx, me, w = make()
    with pytest.raises(InstinctRuntimeError):
        ctx.get_variable("desconocida", L)


def test_set_variable_guarda_en_la_criatura():
    ctx, me, w = make()
    ctx.set_variable("n", 5, L)
    assert me.variables["n"] == 5


def test_perform_action_despacha_y_dice_si_consume_turno():
    ctx, me, w = make()
    assert ctx.perform_action("move", [1, 0, 1], L) is True
    assert (me.x, me.y) == (3, 2)
    assert ctx.perform_action("say", ["hola"], L) is False


def test_call_function_despacha_a_see():
    ctx, me, w = make()
    assert ctx.call_function("see", [2, 2], L) == 2      # casilla propia -> ALLY


def test_move_emite_ruido_en_el_destino():
    ctx, me, w = make()
    ctx.perform_action("move", [1, 0, 1], L)             # anda a (3,2), speed 1
    assert w.sounds_current == [(3, 2, 2, "", "move")]   # 2*speed(1)*move_noise(1)


def test_attack_emite_ruido_fijo():
    ctx, me, w = make()
    ctx.perform_action("attack", [1, 0, 5], L)
    assert w.sounds_current == [(2, 2, 3, "", "attack")]


def test_say_no_emite_ruido():
    ctx, me, w = make()
    ctx.perform_action("say", ["hola"], L)
    assert w.sounds_current == []
