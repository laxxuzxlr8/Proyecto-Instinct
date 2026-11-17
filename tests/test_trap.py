from language.compiler import compile_creature
from world.entities import Terrain, Creature, Trap, TRAP_DAMAGE, TRAP_SNARE_TICKS
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Trapper", faction="hunters"):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision 4\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    return World(Grid(7, 7, grass))


def test_trap_guarda_su_faccion_y_reserva():
    t = Trap(10, "hunters")
    assert t.name == "Trap" and t.char == "^"
    assert t.reserve == 10
    assert t.faction == "hunters"


def test_trap_detona_contra_otra_faccion():
    w = make()
    w.grid.cell_at(3, 3).occupant = Trap(10, "hunters")
    victima = Creature(spec(name="Runner", faction="cordyceps"))
    w.add_creature(victima, 3, 4)          # adyacente al cepo
    salud_antes = victima.health
    trampa = w.grid.occupant_at(3, 3)
    trampa.on_tick(w, 3, 3)
    assert victima.health == salud_antes - TRAP_DAMAGE
    assert victima.asleep_turns == TRAP_SNARE_TICKS
    assert trampa.reserve == 0             # gastado


def test_trap_no_detona_con_aliado_hunter():
    w = make()
    w.grid.cell_at(3, 3).occupant = Trap(10, "hunters")
    aliado = Creature(spec(name="Raider", faction="hunters"))
    w.add_creature(aliado, 3, 4)
    trampa = w.grid.occupant_at(3, 3)
    trampa.on_tick(w, 3, 3)
    assert aliado.health == aliado.species.health   # intacto
    assert trampa.reserve == 10                      # no se gasto


def test_trap_sin_vecinos_no_hace_nada():
    w = make()
    t = Trap(10, "hunters")
    w.grid.cell_at(3, 3).occupant = t
    assert t.on_tick(w, 3, 3) is None
    assert t.reserve == 10
