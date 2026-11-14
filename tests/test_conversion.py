import pytest

from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature, Corpse
from world.grid import Grid
from world.world import World


def asphalt():
    return Terrain("Asphalt", ",", 100, 0)


def _species(name="Runner", faction="cordyceps", infected=1, health=40):
    flag = f"infected {infected}\n" if infected else ""
    return compile_creature(
        f"creature {name}\nfaction {faction}\nhealth {health}\nvision 3\nlifespan 400\n{flag}"
        "start:\n    wait(1)\n")


def make(w=3, h=3, seed=0):
    return World(Grid(w, h, asphalt), seed=seed)


def test_tick_objects_reanima_un_cadaver_agotado():
    w = make()
    sp = _species()
    w.grid.cell_at(1, 1).occupant = Corpse(sp, raise_timer=1)
    w.tick_objects()                       # 1 -> 0: reanima
    nuevo = w.grid.occupant_at(1, 1)
    assert isinstance(nuevo, Creature)
    assert nuevo in w.creatures
    assert nuevo.species is sp and nuevo.health == 40


def test_tick_objects_no_toca_cadaver_que_aun_cuenta():
    w = make()
    corpse = Corpse(_species(), raise_timer=3)
    w.grid.cell_at(0, 0).occupant = corpse
    w.tick_objects()
    assert w.grid.occupant_at(0, 0) is corpse and corpse.raise_timer == 2
