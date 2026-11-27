"""Comportamiento de los 4 cordyceps: escaleras de prioridad e idiomas anti-pillada.
Se montan mundos headless mínimos y se corren turnos reales."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature, Refugio, SporeContamination
from language.compiler import compile_creature
from runtime.turn_context import TurnContext
from runtime.interpreter import run_turn
from runtime.simulation import Simulation


def mundo_grass(w, h):
    grid = Grid(w, h, lambda: Terrain("Grass", ".", 100, 2))
    return World(grid, seed=0)


def cargar(nombre):
    with open(f"creatures/{nombre}.ins", encoding="utf-8") as f:
        return compile_creature(f.read())


def enemigo_pasivo(world, x, y, faction="fireflies", health=100):
    sp = compile_creature(
        f"creature Dummy\nfaction {faction}\nhealth {health}\nvision 3\n"
        "lifespan 999\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    c.health = health
    return c


def turno(species, c, world):
    run_turn(species.program, c, TurnContext(c, world))


# ---------------- Runner ----------------

def test_runner_muerde_al_adyacente_dana_y_cura():
    world = mundo_grass(4, 1)
    runner = cargar("runner")
    c = Creature(runner)
    world.add_creature(c, 0, 0)
    c.health = 20
    enemy = enemigo_pasivo(world, 1, 0)      # adyacente al este
    turno(runner, c, world)
    assert enemy.health == 100 - 12          # consume(enemy_dx,enemy_dy,12,10)
    assert c.health == 20 + 10               # se curó (sin tope)


def test_runner_carga_dos_pasos_hacia_el_enemigo_visible():
    world = mundo_grass(6, 1)
    runner = cargar("runner")
    c = Creature(runner)
    world.add_creature(c, 0, 0)
    enemigo_pasivo(world, 4, 0)              # visible (vision 7), no adyacente
    turno(runner, c, world)
    assert (c.x, c.y) == (2, 0)             # charge: move(enemy_dx, enemy_dy, 2)


def test_runner_rodea_un_muro_en_diagonal():
    world = mundo_grass(3, 3)
    runner = cargar("runner")
    c = Creature(runner)
    world.add_creature(c, 0, 0)
    world.grid.cell_at(1, 1).occupant = Object("Rock", "#", 100)   # muro diagonal
    world.emit_sound(2, 2, 10, "", "move")  # ruido al SE: sound_dx=1, sound_dy=1
    world.swap_sounds()
    turno(runner, c, world)
    assert (c.x, c.y) == (1, 0)             # detour: suelta eje Y, paso horizontal


def test_runner_critico_va_hacia_las_esporas():
    world = mundo_grass(6, 1)
    runner = cargar("runner")
    c = Creature(runner)
    world.add_creature(c, 0, 0)
    c.health = 8                            # crítico (< 12)
    world.grid.terrain_at(3, 0).spores = SporeContamination()   # esporas visibles
    turno(runner, c, world)
    assert c.x == 1                         # se movió un paso hacia las esporas (+x)


# ---------------- Stalker ----------------

def test_stalker_golpea_al_adyacente():
    world = mundo_grass(4, 1)
    stalker = cargar("stalker")
    c = Creature(stalker)
    world.add_creature(c, 0, 0)
    enemy = enemigo_pasivo(world, 1, 0)
    turno(stalker, c, world)
    assert enemy.health == 100 - 20          # attack(enemy_dx, enemy_dy, 20)


def test_stalker_acecha_al_enemigo_visible_un_paso():
    world = mundo_grass(6, 1)
    stalker = cargar("stalker")
    c = Creature(stalker)
    world.add_creature(c, 0, 0)
    enemigo_pasivo(world, 3, 0)              # visible (vision 5), sin ruido
    turno(stalker, c, world)
    assert (c.x, c.y) == (1, 0)             # vel 1 hacia el enemigo (antes lo ignoraba)


# ---------------- Clicker ----------------

def test_clicker_destroza_al_adyacente():
    world = mundo_grass(4, 1)
    clicker = cargar("clicker")
    c = Creature(clicker)
    world.add_creature(c, 0, 0)
    enemy = enemigo_pasivo(world, 1, 0)
    turno(clicker, c, world)
    assert enemy.health == 100 - 25          # attack(enemy_dx, enemy_dy, 25)


def test_clicker_merodea_en_vez_de_esperar_eternamente():
    world = mundo_grass(7, 7)
    clicker = cargar("clicker")
    c = Creature(clicker)
    world.add_creature(c, 3, 3)             # campo abierto, sin enemigos ni ruido
    sim = Simulation(world)
    visitadas = {(c.x, c.y)}
    for _ in range(8):
        sim.run_tick()
        visitadas.add((c.x, c.y))
    assert len(visitadas) > 1                # deambuló (el viejo se quedaba clavado)


# ---------------- Bloater ----------------

def test_bloater_aplasta_al_adyacente():
    world = mundo_grass(4, 1)
    bloater = cargar("bloater")
    c = Creature(bloater)
    world.add_creature(c, 0, 0)
    enemy = enemigo_pasivo(world, 1, 0)
    turno(bloater, c, world)
    assert enemy.health == 100 - 30          # attack(enemy_dx, enemy_dy, 30)


def test_bloater_prioriza_asediar_el_refugio_sobre_el_humano():
    world = mundo_grass(3, 3)
    bloater = cargar("bloater")
    c = Creature(bloater)
    world.add_creature(c, 0, 0)
    world.grid.cell_at(2, 0).occupant = Refugio()    # threat al este (dist 2)
    enemigo_pasivo(world, 0, 2)                       # humano al sur (dist 2)
    turno(bloater, c, world)
    assert (c.x, c.y) == (1, 0)             # se movió hacia el Refugio, no hacia el humano


def test_bloater_no_cria():
    world = mundo_grass(7, 7)
    bloater = cargar("bloater")
    c = Creature(bloater)
    world.add_creature(c, 3, 3)             # sano, solo, campo abierto
    sim = Simulation(world)
    for _ in range(10):
        sim.run_tick()
    assert len(world.creatures) == 1        # ni un bloater nuevo


# ---------------- Humo conjunto ----------------

def test_cordyceps_no_se_quedan_pillados_en_corrida_larga():
    world = mundo_grass(8, 8)
    # muros dispersos
    for (ox, oy) in [(3, 3), (4, 3), (3, 4), (5, 5)]:
        world.grid.cell_at(ox, oy).occupant = Object("Rock", "#", 100)
    for nombre, (sx, sy) in [("runner", (0, 0)), ("stalker", (7, 0)),
                             ("clicker", (0, 7)), ("bloater", (7, 7))]:
        c = Creature(cargar(nombre))
        world.add_creature(c, sx, sy)
    enemigo_pasivo(world, 4, 4, faction="fireflies")
    sim = Simulation(world)
    for _ in range(40):
        sim.run_tick()
    assert world.errors == []               # ningún instinto reventó (sin errores de runtime)


def test_cordyceps_no_se_clavan_en_una_casilla():
    world = mundo_grass(12, 12)
    bichos = []
    for nombre, (sx, sy) in [("runner", (1, 1)), ("stalker", (10, 1)),
                             ("clicker", (1, 10)), ("bloater", (10, 10))]:
        c = Creature(cargar(nombre))
        world.add_creature(c, sx, sy)
        bichos.append(c)
    posiciones = {id(c): set() for c in bichos}
    sim = Simulation(world)
    for _ in range(40):
        for c in bichos:
            posiciones[id(c)].add((c.x, c.y))
        sim.run_tick()
    assert world.errors == []                      # ningún error de runtime
    for visitadas in posiciones.values():
        assert len(visitadas) > 1                  # ninguno clavado en una sola casilla
