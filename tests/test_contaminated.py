"""La función de lenguaje contaminated(x, y): ¿esa casilla tiene esporas ahora?"""
from catalog.functions import Contaminated
from catalog import registry
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Creature, apply_spores
from language.compiler import compile_creature


def _mundo(width=5, height=1):
    return World(Grid(width, height, lambda: Terrain("Grass", ".", 100, 2)), seed=0)


def _bicho(world, x, y, vision=5):
    sp = compile_creature(
        f"creature Probe\nfaction fireflies\nhealth 10\nvision {vision}\n"
        "lifespan 999\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    return c


def test_contaminated_casilla_con_esporas_es_1():
    world = _mundo()
    c = _bicho(world, 0, 0)
    apply_spores(world.grid.terrain_at(1, 0))
    assert Contaminated().evaluate(c, world, (1, 0), None) == 1


def test_contaminated_casilla_limpia_es_0():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert Contaminated().evaluate(c, world, (1, 0), None) == 0


def test_contaminated_fuera_del_mapa_es_0():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert Contaminated().evaluate(c, world, (-1, 0), None) == 0


def test_contaminated_fuera_de_vision_es_0():
    world = _mundo(width=10)
    c = _bicho(world, 0, 0, vision=1)
    apply_spores(world.grid.terrain_at(5, 0))
    assert Contaminated().evaluate(c, world, (5, 0), None) == 0


def test_contaminated_registrada_con_aridad_2():
    assert registry.FUNCTIONS["contaminated"].arity == 2
