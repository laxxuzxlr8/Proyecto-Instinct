from language.compiler import compile_creature
from world.entities import Terrain, Creature, Refugio
from world.grid import Grid
from world.world import World
from catalog.registry import ACTIONS
from language.errors import Location


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(faction="fireflies"):
    src = (f"creature Scav\nfaction {faction}\nhealth 80\nvision 3\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


LOC = Location(1, 1)


def _setup(refugio_faction="fireflies", me_faction="fireflies"):
    w = World(Grid(5, 5, grass))
    me = Creature(spec(me_faction)); w.add_creature(me, 2, 2)
    r = Refugio(); r.owner = refugio_faction
    r.reserve = 40                                  # con margen bajo el tope para que el depósito entre
    w.grid.cell_at(3, 2).occupant = r               # estructura al este
    return w, me, r


def test_stock_deposita_con_conversion_1_a_2():
    w, me, r = _setup()
    base = r.reserve
    ACTIONS["stock"].apply(me, w, [1, 0, 10], LOC)
    assert me.health == 70                           # -10 de vida
    assert r.reserve == base + 20                    # +20 a la estructura (1:2)


def test_stock_no_deposita_en_estructura_de_otra_faccion():
    w, me, r = _setup(refugio_faction="cordyceps")
    base = r.reserve
    ACTIONS["stock"].apply(me, w, [1, 0, 10], LOC)
    assert me.health == 80 and r.reserve == base     # sin efecto


def test_stock_rechaza_amount_no_positivo():
    w, me, r = _setup()
    base = r.reserve
    ACTIONS["stock"].apply(me, w, [1, 0, -5], LOC)   # negativo: nada de drenar la estructura
    ACTIONS["stock"].apply(me, w, [1, 0, 0], LOC)
    assert me.health == 80 and r.reserve == base


def test_stock_consume_el_turno():
    w, me, r = _setup()
    assert ACTIONS["stock"].apply(me, w, [1, 0, 10], LOC) is True


def test_stock_no_supera_el_resource_max():
    w, me, r = _setup()
    r.reserve = r.resource_max - 10                  # 70 de 80
    me.health = 80
    ACTIONS["stock"].apply(me, w, [1, 0, 20], LOC)   # 70 + 20*2 = 110, pero el tope es 80
    assert r.reserve == r.resource_max               # topado en 80
    assert me.health == 60                           # sí se descontó la vida depositada


def test_stock_compila_en_un_ins():
    src = ("creature Scav\nfaction fireflies\nhealth 80\nvision 3\nlifespan 400\n"
           "start:\nstock(1, 0, 5)\ngoto start\n")
    compile_creature(src)                            # no lanza: la acción existe con arity 3
