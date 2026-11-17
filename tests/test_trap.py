import pytest

from language.compiler import compile_creature
from language.errors import Location, InstinctRuntimeError
from world.entities import Terrain, Creature, Trap, TRAP_DAMAGE, TRAP_SNARE_TICKS
from world.grid import Grid
from world.world import World
from catalog.registry import ACTIONS

L = Location(1, 1)
TRAP = ACTIONS["trap"]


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


def _trapper(w, x=3, y=3, health=80):
    me = Creature(spec(name="Trapper", faction="hunters"))
    w.add_creature(me, x, y)
    me.health = health
    return me


def test_accion_trap_coloca_cepo_y_gasta_vida():
    w = make()
    me = _trapper(w, 3, 3, health=80)
    assert TRAP.apply(me, w, [1, 0, 20], L) is True
    puesto = w.grid.occupant_at(4, 3)
    assert isinstance(puesto, Trap)
    assert puesto.faction == "hunters" and puesto.reserve == 20
    assert me.health == 60                 # 80 - 20


def test_accion_trap_aborta_sin_casilla_libre_pero_consume_turno():
    w = make()
    me = _trapper(w, 3, 3, health=80)
    otro = Creature(spec(name="Raider", faction="hunters"))
    w.add_creature(otro, 4, 3)             # casilla objetivo ocupada
    assert TRAP.apply(me, w, [1, 0, 20], L) is True
    assert me.health == 80                 # no gasto: aborto
    assert w.grid.occupant_at(4, 3) is otro


def test_accion_trap_aborta_si_no_le_alcanza_la_vida():
    w = make()
    me = _trapper(w, 3, 3, health=15)
    TRAP.apply(me, w, [1, 0, 20], L)       # health (15) <= amount (20)
    assert me.health == 15
    assert w.grid.occupant_at(4, 3) is None


def test_accion_trap_valida_direccion_y_tipo():
    w = make()
    me = _trapper(w)
    with pytest.raises(InstinctRuntimeError):
        TRAP.apply(me, w, [2, 0, 5], L)
    with pytest.raises(InstinctRuntimeError):
        TRAP.apply(me, w, [1, 0, "x"], L)


def test_cepo_detona_al_cerrar_el_tick_y_desaparece():
    w = make()
    me = _trapper(w, 3, 3, health=80)
    TRAP.apply(me, w, [1, 0, 20], L)       # cepo en (4, 3)
    victima = Creature(spec(name="Runner", faction="cordyceps"))
    w.add_creature(victima, 4, 4)          # adyacente al cepo
    salud_antes = victima.health

    w.end_of_tick()

    # age_and_cull resta 1 de vida a toda criatura; el cepo resta TRAP_DAMAGE
    assert victima.health == salud_antes - 1 - TRAP_DAMAGE
    assert victima.asleep_turns == TRAP_SNARE_TICKS
    assert w.grid.occupant_at(4, 3) is None    # cepo gastado y retirado
