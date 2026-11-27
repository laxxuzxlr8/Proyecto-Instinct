"""cover_dx/dy/dist: el terreno Cover (conceals) más cercano en visión."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Creature
from language.compiler import compile_creature
from runtime.perceptions import PERCEPTIONS_TABLE as P


def _mundo():
    return World(Grid(7, 1, lambda: Terrain("Grass", ".", 100, 2)), seed=0)


def _bicho(world, x, y, vision=6):
    sp = compile_creature("creature Probe\nfaction hunters\nhealth 70\n"
                          f"vision {vision}\nlifespan 999\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    return c


def test_cover_apunta_al_cover_mas_cercano():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(3, 0).terrain = Terrain("Cover", '"', 100, 2, conceals=True)
    assert P["cover_dist"](c, world) == 3
    assert P["cover_dx"](c, world) == 1
    assert P["cover_dy"](c, world) == 0


def test_cover_sin_cover_es_menos_uno():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert P["cover_dist"](c, world) == -1


def test_cover_registrada_en_ambos_sitios():
    from catalog.names import PERCEPTIONS
    assert {"cover_dx", "cover_dy", "cover_dist"} <= PERCEPTIONS
    assert set(P) == PERCEPTIONS
