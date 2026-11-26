from world.world import World
from world.grid import Grid
from world.entities import Terrain, Creature
from runtime.simulation import Simulation
from language.compiler import compile_creature


def grass():
    return Terrain("Grass", ".", 100, 2)


PRESA = ("creature Presa\nfaction g\nhealth 40\nvision 3\nlifespan 400\n"
         "start:\nwait(1)\ngoto start\n")

ATACANTE = ("creature Pico\nfaction f\nhealth 40\nvision 3\nlifespan 400\n"
            "start:\nattack(1, 0, 5)\ngoto start\n")


def test_attack_emite_lunge_hacia_la_casilla_golpeada():
    w = World(Grid(3, 3, grass))
    w.add_creature(Creature(compile_creature(ATACANTE)), 0, 1)   # ataca hacia el este
    w.add_creature(Creature(compile_creature(PRESA)), 1, 1)
    Simulation(w).run_tick()
    assert ("lunge", 0, 1, 1, 1) in w.fx_prev


def test_attack_sin_direccion_no_emite_lunge():
    src = ("creature Q\nfaction f\nhealth 40\nvision 3\nlifespan 400\n"
           "start:\nattack(0, 0, 5)\ngoto start\n")          # golpea su propio terreno
    w = World(Grid(3, 3, grass))
    w.add_creature(Creature(compile_creature(src)), 1, 1)
    Simulation(w).run_tick()
    assert all(fx[0] != "lunge" for fx in w.fx_prev)


def _tirador(ammo="3"):
    return (f"creature Tira\nfaction f\nhealth 40\nvision 4\nlifespan 400\nammo {ammo}\n"
            "start:\nshoot(1, 0, 5)\ngoto start\n")


def test_shoot_traza_hasta_el_ocupante_golpeado():
    w = World(Grid(6, 1, grass))
    w.add_creature(Creature(compile_creature(_tirador())), 0, 0)
    w.add_creature(Creature(compile_creature(PRESA)), 3, 0)     # a 3 casillas al este
    Simulation(w).run_tick()
    assert ("tracer", 0, 0, 3, 0) in w.fx_prev


def test_shoot_sin_blanco_traza_hasta_el_alcance():
    w = World(Grid(10, 1, grass))
    w.add_creature(Creature(compile_creature(_tirador())), 0, 0)   # vision 4, nada delante
    Simulation(w).run_tick()
    assert ("tracer", 0, 0, 4, 0) in w.fx_prev     # llega hasta vision


def test_shoot_en_seco_sin_municion_no_traza():
    w = World(Grid(6, 1, grass))
    w.add_creature(Creature(compile_creature(_tirador(ammo="0"))), 0, 0)
    Simulation(w).run_tick()
    assert all(fx[0] != "tracer" for fx in w.fx_prev)


def test_emit_fx_se_acumula_en_current_y_swap_lo_pasa_a_prev():
    w = World(Grid(3, 3, grass))
    w.emit_fx("lunge", 1, 1, 2, 1)
    assert w.fx_current == [("lunge", 1, 1, 2, 1)]
    assert w.fx_prev == []
    w.swap_fx()
    assert w.fx_prev == [("lunge", 1, 1, 2, 1)]
    assert w.fx_current == []


def test_end_of_tick_hace_swap_y_un_tick_sin_fx_deja_prev_vacio():
    w = World(Grid(3, 3, grass))
    w.emit_fx("tracer", 0, 0, 2, 2)
    w.end_of_tick()
    assert w.fx_prev == [("tracer", 0, 0, 2, 2)]   # el swap corre en end_of_tick
    w.end_of_tick()
    assert w.fx_prev == []                          # tick sin emisiones
