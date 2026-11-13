from language.compiler import compile_creature
from world.entities import Terrain, Creature
from world.grid import Grid
from world.world import World
from runtime.interpreter import run_turn
from runtime.turn_context import TurnContext


def grass():
    return Terrain("Grass", ".", 100, 2)


def place(world, src, x, y):
    creature = Creature(compile_creature(src))
    world.add_creature(creature, x, y)
    return creature


def run(world, creature):
    run_turn(creature.species.program, creature, TurnContext(creature, world))


def test_la_criatura_se_mueve_en_el_mundo_real():
    src = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           "start:\nmove(1, 0, 1)\ngoto start\n")
    w = World(Grid(5, 5, grass))
    me = place(w, src, 1, 2)
    run(w, me)
    assert (me.x, me.y) == (2, 2)
    assert w.grid.occupant_at(2, 2) is me


def test_la_memoria_persiste_entre_turnos():
    # cuenta cuántas veces ha ejecutado; la variable sobrevive de un turno al otro
    src = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           "start:\nn = n + 1\nwait(1)\ngoto start\n")
    w = World(Grid(3, 3, grass))
    me = place(w, src, 1, 1)
    me.variables["n"] = 0
    run(w, me)
    run(w, me)
    assert me.variables["n"] == 2


def test_la_criatura_percibe_al_enemigo_y_lo_ataca():
    src = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           "start:\nif enemies_near > 0 goto fight\nwait(1)\ngoto start\n"
           "fight:\nattack(enemy_dx, enemy_dy, 20)\ngoto start\n")
    w = World(Grid(5, 5, grass))
    me = place(w, src, 2, 2)
    enemy = place(w, "creature Ent\nfaction fangorn\nhealth 50\nvision 4\nlifespan 400\n"
                     "start:\nwait(1)\ngoto start\n", 3, 2)
    run(w, me)
    assert enemy.health == 30
