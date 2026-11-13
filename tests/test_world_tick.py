from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard", health=80, lifespan=400):
    src = (f"creature {name}\nfaction {faction}\nhealth {health}\nvision 4\n"
           f"lifespan {lifespan}\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make(w=3, h=3):
    return World(Grid(w, h, grass))


def test_age_and_cull_envejece_a_los_vivos():
    w = make()
    c = Creature(spec())
    w.add_creature(c, 0, 0)
    w.age_and_cull()
    assert c.health == 79 and c.age == 1


def test_age_and_cull_mata_por_vida():
    w = make()
    c = Creature(spec(health=1))
    w.add_creature(c, 0, 0)
    w.age_and_cull()                 # 1 - 1 = 0 -> muere
    assert c not in w.creatures
    assert w.grid.occupant_at(0, 0) is None


def test_age_and_cull_mata_por_vejez():
    w = make()
    c = Creature(spec(lifespan=5))
    c.age = 4                        # 4 + 1 = 5 >= lifespan -> muere
    w.add_creature(c, 0, 0)
    w.age_and_cull()
    assert c not in w.creatures
