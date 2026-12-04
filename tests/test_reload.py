from world.grid import Grid
from world.world import World, RELOAD_COST
from world.entities import Terrain, Creature, Refugio, Object
from language.compiler import compile_creature
from catalog.actions import Reload


def _mundo(w=3, h=1):
    return World(Grid(w, h, lambda: Terrain("Grass", ".", 100, 2)), seed=0)


def _tirador(faction="fireflies", ammo=4):
    src = (f"creature Gunner\nfaction {faction}\nhealth 50\nvision 5\n"
           f"lifespan 99\nammo {ammo}\nstart:\n    wait(1)\n")
    c = Creature(compile_creature(src))
    c.ammo = 0                      # llega sin balas; a tope = su ammo de especie
    return c


def test_reload_desde_estructura_aliada_rellena_y_drena():
    w = _mundo()
    c = _tirador(); w.add_creature(c, 0, 0)
    refu = Refugio(); refu.reserve = 100
    w.grid.cell_at(1, 0).occupant = refu
    w.reload_from(c, 1, 0)
    assert c.ammo == 4                       # a tope (species.ammo)
    assert refu.reserve == 100 - RELOAD_COST


def test_reload_desde_supplies():
    w = _mundo()
    c = _tirador(faction="hunters"); w.add_creature(c, 0, 0)
    sup = Object("Supplies", "$", 100)
    w.grid.cell_at(1, 0).occupant = sup
    w.reload_from(c, 1, 0)
    assert c.ammo == 4 and sup.reserve == 100 - RELOAD_COST


def test_reload_aborta_sin_arma():
    w = _mundo()
    sin_arma = _tirador(ammo=0); w.add_creature(sin_arma, 0, 0)
    refu = Refugio(); refu.reserve = 100
    w.grid.cell_at(1, 0).occupant = refu
    w.reload_from(sin_arma, 1, 0)
    assert sin_arma.ammo == 0 and refu.reserve == 100    # ni rellena ni drena


def test_reload_aborta_si_ya_esta_llena():
    w = _mundo()
    c = _tirador(); c.ammo = 4; w.add_creature(c, 0, 0)
    refu = Refugio(); refu.reserve = 100
    w.grid.cell_at(1, 0).occupant = refu
    w.reload_from(c, 1, 0)
    assert refu.reserve == 100                           # no malgasta la fuente


def test_reload_aborta_estructura_ajena():
    w = _mundo()
    c = _tirador(faction="hunters"); w.add_creature(c, 0, 0)
    refu = Refugio()                                     # owner = fireflies
    w.grid.cell_at(1, 0).occupant = refu
    w.reload_from(c, 1, 0)
    assert c.ammo == 0


def test_reload_aborta_sin_fuente_ni_reserva():
    w = _mundo()
    c = _tirador(); w.add_creature(c, 0, 0)
    w.reload_from(c, 1, 0)                               # casilla vacía
    assert c.ammo == 0
    sup = Object("Supplies", "$", 0); sup.reserve = 0
    w.grid.cell_at(1, 0).occupant = sup
    w.reload_from(c, 1, 0)
    assert c.ammo == 0                                   # fuente agotada


def test_reload_action_consume_turno_aunque_aborte():
    w = _mundo()
    c = _tirador(); w.add_creature(c, 0, 0)              # sin fuente adyacente
    consumido = Reload().apply(c, w, [1, 0], None)
    assert consumido is True
