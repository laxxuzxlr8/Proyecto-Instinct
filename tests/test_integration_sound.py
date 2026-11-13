"""Prueba de integración del sistema de sonido: un clicker ciego (vision 1,
hearing 8) debe caminar hacia un ruido que está fuera de su vista."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Creature
from language.compiler import compile_creature
from runtime.turn_context import TurnContext
from runtime.interpreter import run_turn


def test_blind_clicker_walks_toward_sound():
    grid = Grid(10, 1, lambda: Terrain("Grass", ".", 100, 2))
    world = World(grid, seed=0)
    with open("creatures/clicker.ins", encoding="utf-8") as f:
        clicker = compile_creature(f.read())
    c = Creature(clicker)
    world.add_creature(c, 0, 0)

    # un ruido fuerte a la derecha, oído este turno (buffer prev)
    world.emit_sound(5, 0, 10, "", "move")
    world.swap_sounds()

    run_turn(clicker.program, c, TurnContext(c, world))
    assert c.x == 1          # se movió un paso hacia el sonido (+x)


def test_runner_persigue_el_sonido_sin_ver_enemigo():
    grid = Grid(10, 1, lambda: Terrain("Grass", ".", 100, 2))
    world = World(grid, seed=0)
    with open("creatures/runner.ins", encoding="utf-8") as f:
        runner = compile_creature(f.read())
    c = Creature(runner)
    world.add_creature(c, 0, 0)
    world.emit_sound(5, 0, 10, "", "move")   # ruido a la derecha, sin enemigo a la vista
    world.swap_sounds()
    run_turn(runner.program, c, TurnContext(c, world))
    assert c.x == 2          # chase: move(sound_dx, sound_dy, 2) -> dos pasos hacia +x


def test_asphalt_y_cover_cargan_con_sus_atributos():
    from loading.elements import load_terrain
    with open("terrains/asphalt.te", encoding="utf-8") as f:
        asphalt = load_terrain(f.read(), "asphalt.te")
    assert asphalt.move_noise == 2
    with open("terrains/cover.te", encoding="utf-8") as f:
        cover = load_terrain(f.read(), "cover.te")
    assert cover.conceals is True and cover.move_noise == 0
