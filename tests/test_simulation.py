from language.compiler import compile_creature
from world.entities import Terrain, Creature
from world.grid import Grid
from world.world import World
from runtime.simulation import Simulation


def grass():
    return Terrain("Grass", ".", 100, 2)


def mover(name="Uruk", faction="isengard", health=80, lifespan=400):
    src = (f"creature {name}\nfaction {faction}\nhealth {health}\nvision 4\n"
           f"lifespan {lifespan}\nstart:\nmove(1, 0, 1)\ngoto start\n")
    return compile_creature(src)


def speaker(name, faction="f"):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision 4\nlifespan 400\n"
           f'start:\nsay("{name}")\nwait(1)\ngoto start\n')
    return compile_creature(src)


def test_cada_criatura_actua_una_vez_por_tick():
    w = World(Grid(5, 5, grass))
    a = Creature(mover()); w.add_creature(a, 0, 0)
    b = Creature(mover(name="Dwarf", faction="erebor")); w.add_creature(b, 0, 4)
    Simulation(w).run_tick()
    assert a.x == 1 and b.x == 1          # ambas se movieron una casilla


def test_orden_determinista_con_misma_semilla():
    def corrida(seed):
        w = World(Grid(5, 1, grass), seed=seed)
        for i, nm in enumerate(["A", "B", "C", "D"]):
            w.add_creature(Creature(speaker(nm)), i, 0)
        Simulation(w).run_tick()
        return [nombre for (nombre, _valor) in w.log]
    assert corrida(42) == corrida(42)     # mismo seed -> mismo orden (repetible)


def test_dormida_salta_el_turno_y_decrementa():
    w = World(Grid(5, 5, grass))
    c = Creature(mover()); w.add_creature(c, 0, 0)
    c.asleep_turns = 2
    sim = Simulation(w)
    sim.run_tick()
    assert c.asleep_turns == 1 and c.x == 0     # no se movió
    sim.run_tick()
    assert c.asleep_turns == 0 and c.x == 0
    sim.run_tick()
    assert c.x == 1                             # ya despierta: se mueve


def test_recien_nacida_no_actua_su_tick_pero_si_el_siguiente():
    src = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           'start:\nsay("x")\nreproduce(1, 0, 30)\ngoto start\n')
    w = World(Grid(5, 1, grass))
    mother = Creature(compile_creature(src)); w.add_creature(mother, 0, 0)
    sim = Simulation(w)
    sim.run_tick()                              # solo la madre está en la foto
    child = w.grid.occupant_at(1, 0)
    assert child is not None and child is not mother
    assert len(w.log) == 1                      # la cría recién nacida NO actuó
    sim.run_tick()
    assert len(w.log) == 3                      # madre + cría -> la cría ya actúa


def test_muerta_a_media_ronda_no_actua():
    killer = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
              'start:\nsay("A")\nattack(enemy_dx, enemy_dy, 50)\ngoto start\n')
    victim = ("creature Ent\nfaction fangorn\nhealth 1\nvision 4\nlifespan 400\n"
              'start:\nsay("B")\nwait(1)\ngoto start\n')
    w = World(Grid(5, 1, grass), seed=0)        # seed con el que A actúa antes que B
    a = Creature(compile_creature(killer)); w.add_creature(a, 0, 0)
    b = Creature(compile_creature(victim)); w.add_creature(b, 1, 0)
    Simulation(w).run_tick()
    assert b not in w.creatures                 # A lo mató
    dichos = [valor for (_n, valor) in w.log]
    assert "B" not in dichos                    # B no llegó a hablar


def test_error_de_ejecucion_mata_a_la_criatura_y_se_loguea():
    src = ("creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           "start:\nn = n + 1\nwait(1)\ngoto start\n")   # lee n sin asignar
    w = World(Grid(3, 3, grass))
    c = Creature(compile_creature(src)); w.add_creature(c, 1, 1)
    Simulation(w).run_tick()
    assert c not in w.creatures                 # murió por el error
    assert len(w.errors) == 1                   # se registró


def test_run_corre_varios_ticks_e_incrementa_el_reloj():
    w = World(Grid(5, 5, grass))
    c = Creature(speaker("A")); w.add_creature(c, 2, 2)
    Simulation(w).run(3)
    assert w.tick == 3


def test_criatura_muere_de_vieja_tras_los_ticks():
    w = World(Grid(3, 3, grass))
    c = Creature(mover(lifespan=3)); w.add_creature(c, 0, 0)
    Simulation(w).run(3)                        # edad 1,2,3 -> al 3er cierre muere
    assert c not in w.creatures
