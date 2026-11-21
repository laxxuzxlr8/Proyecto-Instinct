"""La función de lenguaje free(x, y): ¿es pisable esa casilla ahora?"""
from catalog.functions import Free
from catalog import registry
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature
from language.compiler import compile_creature


def _mundo(width=5, height=1):
    grid = Grid(width, height, lambda: Terrain("Grass", ".", 100, 2))
    return World(grid, seed=0)


def _bicho(world, x, y, vision=5):
    sp = compile_creature(
        f"creature Probe\nfaction cordyceps\nhealth 10\nvision {vision}\n"
        "lifespan 999\ninfected 1\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    return c


def test_free_casilla_vacia_pisable_es_1():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert Free().evaluate(c, world, (1, 0), None) == 1


def test_free_fuera_del_mapa_es_0():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert Free().evaluate(c, world, (-1, 0), None) == 0


def test_free_agua_no_pisable_es_0():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(1, 0).terrain = Terrain("Water", "~", 100, 2, walkable=False)
    assert Free().evaluate(c, world, (1, 0), None) == 0


def test_free_casilla_ocupada_es_0():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(1, 0).occupant = Object("Rock", "#", 100)
    assert Free().evaluate(c, world, (1, 0), None) == 0


def test_free_fuera_de_vision_es_0():
    world = _mundo(width=10)             # ancho 10 para que (5,0) exista pero no se vea
    c = _bicho(world, 0, 0, vision=1)
    assert Free().evaluate(c, world, (5, 0), None) == 0


def test_free_registrada_con_aridad_2():
    assert registry.FUNCTIONS["free"].arity == 2
