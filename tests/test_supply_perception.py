"""supply_dx/dy/dist: el objeto Supplies más cercano en visión (no cualquier objeto)."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature
from language.compiler import compile_creature
from runtime.perceptions import PERCEPTIONS_TABLE as P


def _mundo(w=7):
    grid = Grid(w, 1, lambda: Terrain("Grass", ".", 100, 2))
    return World(grid, seed=0)


def _bicho(world, x, y, vision=6):
    sp = compile_creature(
        f"creature Probe\nfaction fireflies\nhealth 70\nvision {vision}\n"
        "lifespan 999\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    return c


def test_supply_apunta_al_supplies_mas_cercano():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(3, 0).occupant = Object("Supplies", "$", 100)
    assert P["supply_dist"](c, world) == 3
    assert P["supply_dx"](c, world) == 1
    assert P["supply_dy"](c, world) == 0


def test_supply_ignora_las_rocas():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(1, 0).occupant = Object("Rock", "#", 100)   # roca más cerca
    world.grid.cell_at(4, 0).occupant = Object("Supplies", "$", 100)
    assert P["supply_dist"](c, world) == 4      # ignora la roca, va al Supplies
    assert P["supply_dx"](c, world) == 1


def test_supply_sin_supplies_es_menos_uno():
    world = _mundo()
    c = _bicho(world, 0, 0)
    world.grid.cell_at(1, 0).occupant = Object("Rock", "#", 100)
    assert P["supply_dist"](c, world) == -1


def test_supply_registrada_en_ambos_sitios():
    from catalog.names import PERCEPTIONS
    assert {"supply_dx", "supply_dy", "supply_dist"} <= PERCEPTIONS
    assert set(P) == PERCEPTIONS
