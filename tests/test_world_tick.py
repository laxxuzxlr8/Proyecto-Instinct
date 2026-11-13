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


def test_regenerate_terrain_recupera_sin_pasar_del_maximo():
    w = make()
    a = w.grid.terrain_at(0, 0)
    b = w.grid.terrain_at(1, 0)
    a.damage(10)   # 90
    b.damage(1)    # 99
    w.regenerate_terrain()
    assert a.reserve == 92     # +2
    assert b.reserve == 100    # 99 + 2, con tope en resource_max


def test_cull_dead_objects_quita_agotados_y_deja_terreno():
    w = make()
    dead = Object("Rock", "#", 100); dead.reserve = 0
    alive = Object("Rock", "#", 100)        # reserva 100
    w.grid.cell_at(0, 0).occupant = dead
    w.grid.cell_at(1, 0).occupant = alive
    w.cull_dead_objects()
    assert w.grid.occupant_at(0, 0) is None
    assert w.grid.terrain_at(0, 0).name == "Grass"
    assert w.grid.occupant_at(1, 0) is alive


def test_cull_dead_objects_no_toca_criaturas():
    w = make()
    c = Creature(spec())
    c.health = 0                            # reserva 0, pero es criatura, no objeto
    w.add_creature(c, 0, 0)
    w.cull_dead_objects()
    assert c in w.creatures                 # a las criaturas las mata age_and_cull


def test_swap_sounds():
    w = make()
    w.sounds_current = [(0, 0, 8, "AWOOO", "roar")]
    w.swap_sounds()
    assert w.sounds_prev == [(0, 0, 8, "AWOOO", "roar")]
    assert w.sounds_current == []


def test_end_of_tick_ejecuta_los_cuatro_pasos():
    w = make()
    c = Creature(spec(health=5)); w.add_creature(c, 0, 0)
    w.grid.terrain_at(2, 2).damage(10)      # 90
    obj = Object("Rock", "#", 100); obj.reserve = 0
    w.grid.cell_at(1, 1).occupant = obj
    w.sounds_current = [(0, 0, 8, "x", "roar")]
    w.end_of_tick()
    assert c.health == 4 and c.age == 1              # 1) envejecer
    assert w.grid.terrain_at(2, 2).reserve == 92     # 3) regenerar
    assert w.grid.occupant_at(1, 1) is None          # 4) objetos agotados
    assert w.sounds_prev == [(0, 0, 8, "x", "roar")] and w.sounds_current == []   # sonidos
