from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from runtime.perceptions import PERCEPTIONS_TABLE as P


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard", vision=3):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision {vision}\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    w = World(Grid(7, 7, grass))
    me = Creature(spec())
    w.add_creature(me, 3, 3)
    return w, me


def test_percepciones_propias():
    w, me = make()
    assert P["health"](me, w) == 80
    assert P["x"](me, w) == 3 and P["y"](me, w) == 3
    assert P["species"](me, w) == "Uruk"
    assert P["faction"](me, w) == "isengard"
    assert P["vision"](me, w) == 3
    assert P["terrain_here"](me, w) == "Grass"
    assert P["reserve_here"](me, w) == 100


def test_percepciones_de_mundo():
    w, me = make()
    assert P["width"](me, w) == 7 and P["height"](me, w) == 7
    assert P["tick"](me, w) == 0
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 5, 3)
    assert P["total_creatures"](me, w) == 1      # sin contarse
    assert P["total_allies"](me, w) == 0
    assert P["total_enemies"](me, w) == 1


def test_random_usa_el_generador_sembrado():
    w, me = make()
    valores = {P["random"](me, w) for _ in range(20)}
    assert all(0 <= v <= 99 for v in valores)
    assert len(valores) > 1                      # cambia entre lecturas


def test_cercanos_cuentan_dentro_de_vision():
    w, me = make()
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 4, 3)   # dist 1
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 6, 6)   # dist 3
    w.add_creature(Creature(spec(faction="isengard")), 2, 3)              # aliado dist 1
    w.grid.cell_at(3, 4).occupant = Object("Rock", "#", 100)             # objeto dist 1
    assert P["enemies_near"](me, w) == 2
    assert P["allies_near"](me, w) == 1
    assert P["objects_near"](me, w) == 1


def test_enemigo_mas_cercano_direccion_y_distancia():
    w, me = make()
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 5, 3)   # a la derecha, dist 2
    assert P["enemy_dist"](me, w) == 2
    assert P["enemy_dx"](me, w) == 1 and P["enemy_dy"](me, w) == 0


def test_sin_enemigo_visible_devuelve_menos_uno_y_cero():
    w, me = make()
    assert P["enemy_dist"](me, w) == -1
    assert P["enemy_dx"](me, w) == 0 and P["enemy_dy"](me, w) == 0


def test_empate_es_determinista():
    w, me = make()
    # dos enemigos a la misma distancia (1): se elige siempre el mismo
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 4, 3)
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 2, 3)
    d1 = (P["enemy_dx"](me, w), P["enemy_dy"](me, w))
    d2 = (P["enemy_dx"](me, w), P["enemy_dy"](me, w))
    assert d1 == d2


def test_roars_near_y_last_roar():
    w, me = make()                                # vision 3, centro (3,3)
    w.sounds_prev = [(4, 3, 8, "hom", "roar"), (6, 3, 8, "khazad", "roar")]  # dist 1 y 3, dentro de oído
    assert P["roars_near"](me, w) == 2
    assert P["last_roar"](me, w) == "khazad"      # el último de los oídos
    w.sounds_prev = []
    assert P["roars_near"](me, w) == 0 and P["last_roar"](me, w) == ""


def test_la_tabla_cubre_todas_las_percepciones():
    from catalog.names import PERCEPTIONS
    assert set(P) == PERCEPTIONS
