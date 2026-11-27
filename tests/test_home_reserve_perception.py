"""home_reserve: provisiones de la estructura propia más cercana en visión."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Creature, Refugio, Hive
from language.compiler import compile_creature
from runtime.perceptions import PERCEPTIONS_TABLE as P


def _mundo(w=7):
    grid = Grid(w, 1, lambda: Terrain("Grass", ".", 100, 2))
    return World(grid, seed=0)


def _bicho(world, x, y, faction="fireflies", vision=6):
    sp = compile_creature(f"creature Probe\nfaction {faction}\nhealth 70\n"
                          f"vision {vision}\nlifespan 999\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    return c


def test_home_reserve_lee_la_reserva_del_refugio_propio():
    world = _mundo()
    c = _bicho(world, 0, 0)
    refu = Refugio(resource_max=300)
    refu.reserve = 180
    world.grid.cell_at(3, 0).occupant = refu
    assert P["home_reserve"](c, world) == 180


def test_home_reserve_ignora_estructura_ajena():
    world = _mundo()
    c = _bicho(world, 0, 0, faction="fireflies")
    world.grid.cell_at(2, 0).occupant = Hive()          # owner cordyceps
    assert P["home_reserve"](c, world) == 0


def test_home_reserve_sin_estructura_es_cero():
    world = _mundo()
    c = _bicho(world, 0, 0)
    assert P["home_reserve"](c, world) == 0


def test_home_reserve_registrada_en_ambos_sitios():
    from catalog.names import PERCEPTIONS
    assert "home_reserve" in PERCEPTIONS
    assert set(P) == PERCEPTIONS
