from world.world import World
from world.grid import Grid
from world.entities import Terrain, Creature
from runtime.simulation import Simulation
from language.compiler import compile_creature


def grass():
    return Terrain("Grass", ".", 100, 2)


PRESA = ("creature Presa\nfaction g\nhealth 40\nvision 3\nlifespan 400\n"
         "start:\nwait(1)\ngoto start\n")


def test_emit_fx_se_acumula_en_current_y_swap_lo_pasa_a_prev():
    w = World(Grid(3, 3, grass))
    w.emit_fx("lunge", 1, 1, 2, 1)
    assert w.fx_current == [("lunge", 1, 1, 2, 1)]
    assert w.fx_prev == []
    w.swap_fx()
    assert w.fx_prev == [("lunge", 1, 1, 2, 1)]
    assert w.fx_current == []


def test_end_of_tick_hace_swap_y_un_tick_sin_fx_deja_prev_vacio():
    w = World(Grid(3, 3, grass))
    w.emit_fx("tracer", 0, 0, 2, 2)
    w.end_of_tick()
    assert w.fx_prev == [("tracer", 0, 0, 2, 2)]   # el swap corre en end_of_tick
    w.end_of_tick()
    assert w.fx_prev == []                          # tick sin emisiones
