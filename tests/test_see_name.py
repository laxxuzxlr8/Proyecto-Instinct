from language.compiler import compile_creature
from language.errors import Location
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from catalog.registry import FUNCTIONS

L = Location(1, 1)
SEE = FUNCTIONS["see"]
NAME = FUNCTIONS["name"]


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard", vision=2):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision {vision}\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    w = World(Grid(5, 5, grass))
    me = Creature(spec())
    w.add_creature(me, 2, 2)
    return w, me


def test_see_fuera_de_vision_es_none():
    w, me = make()                      # vision 2, centro (2,2)
    assert SEE.evaluate(me, w, [2, 2 + 3], L) == -1    # NONE: dist 3 > 2


def test_see_casilla_propia_es_ally():
    w, me = make()
    assert SEE.evaluate(me, w, [2, 2], L) == 2         # ALLY


def test_see_fuera_de_mapa_dentro_de_vision_es_object():
    w = World(Grid(5, 5, grass))
    me = Creature(spec(vision=2))
    w.add_creature(me, 0, 2)            # pegado al borde izquierdo
    assert SEE.evaluate(me, w, [-1, 2], L) == 1        # OBJECT: fuera de mapa, dist 1


def test_see_terreno_vacio_es_ground():
    w, me = make()
    assert SEE.evaluate(me, w, [3, 2], L) == 0         # GROUND


def test_see_aliado_y_enemigo():
    w, me = make()
    ally = Creature(spec(faction="isengard"))
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(ally, 3, 2)
    w.add_creature(enemy, 1, 2)
    assert SEE.evaluate(me, w, [3, 2], L) == 2         # ALLY
    assert SEE.evaluate(me, w, [1, 2], L) == 3         # ENEMY


def test_see_objeto_es_object():
    w, me = make()
    w.grid.cell_at(3, 2).occupant = Object("Rock", "#", 100)
    assert SEE.evaluate(me, w, [3, 2], L) == 1         # OBJECT


def test_name_devuelve_nombres_y_vacio_fuera_de_rango():
    w, me = make()
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 1, 2)
    assert NAME.evaluate(me, w, [1, 2], L) == "Ent"    # especie de la criatura
    assert NAME.evaluate(me, w, [3, 2], L) == "Grass"  # terreno
    assert NAME.evaluate(me, w, [2, 2 + 3], L) == ""   # fuera de visión
    assert NAME.evaluate(me, w, [-1, 2], L) == ""      # fuera de mapa


def test_see_y_name_ocultan_a_quien_esta_en_cover():
    w, me = make()                      # observador en (2,2), vision 2
    w.grid.set_terrain(2, 3, Terrain("Cover", '"', 0, 0, conceals=True))
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 2, 3)         # adyacente (dist 1), pero en cover
    assert SEE.evaluate(me, w, [2, 3], L) == 0          # GROUND, no ENEMY
    assert NAME.evaluate(me, w, [2, 3], L) == "Cover"   # el terreno, no "Ent"


def test_see_ve_a_quien_esta_en_hierba():
    w, me = make()
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 2, 3)         # hierba normal
    assert SEE.evaluate(me, w, [2, 3], L) == 3          # ENEMY
