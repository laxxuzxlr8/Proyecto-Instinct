from app.inspector import describe_expr, describe_instruction, inspect_lines, MAX_VARS
from language.ast import (Literal, Variable, UnaryOp, BinaryOp, FunctionCall)
from language.errors import Location
from language.compiler import compile_creature
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Creature, Corpse, apply_spores

LOC = Location(1, 1)


def grass():
    return Terrain("Grass", ".", 100, 2)


CRE = ("creature Runner\nfaction cordyceps\nhealth 60\nvision 5\nlifespan 300\n"
       "start:\nwait(1)\ngoto start\n")


def _texts(lines):
    return [o[1] for o in lines if o[0] in ("line", "sep", "header")]


def test_describe_expr_casos():
    assert describe_expr(Literal(3, LOC)) == "3"
    assert describe_expr(Literal("hola", LOC)) == '"hola"'
    assert describe_expr(Variable("x", LOC)) == "x"
    assert describe_expr(UnaryOp("not", Variable("x", LOC), LOC)) == "not x"
    assert describe_expr(UnaryOp("-", Literal(3, LOC), LOC)) == "-3"
    assert describe_expr(BinaryOp("+", Literal(1, LOC), Literal(2, LOC), LOC)) == "1 + 2"
    assert describe_expr(FunctionCall("see", [Literal(1, LOC), Literal(0, LOC)], LOC)) == "see(1, 0)"


def test_describe_instruction_casos():
    prog = compile_creature(
        "creature T\nfaction f\nhealth 10\nvision 3\nlifespan 100\n"
        "start:\ncont = 1 + 2\nif cont goto done\nmove(1, 0, 1)\ndone:\ngoto start\n").program
    textos = [describe_instruction(i) for i in prog.instructions]
    # 'start' es etiqueta implícita (no es nodo); 'done:' sí es un nodo Label
    assert textos == ["cont = 1 + 2", "if cont goto done", "move(1, 0, 1)", "done:", "goto start"]


def test_inspect_criatura_incluye_stats_ultima_accion_y_memoria():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CRE)); world.add_creature(c, 1, 2)
    c.variables = {"objetivo": 3, "modo": 1}
    c.last_action = c.species.program.instructions[0]      # la accion wait(1)
    lines = inspect_lines(("creature", c), world)
    assert lines[0][0] == "header" and "Runner" in lines[0][1]
    assert all(o[0] != "bar" for o in lines)               # sin barras: vida en texto
    textos = " | ".join(_texts(lines))
    assert "Vida: 60/60" in textos
    assert "Edad" in textos and "Pos (1, 2)" in textos
    assert "objetivo = 3" in textos and "modo = 1" in textos
    assert "ultima accion" in textos
    assert "wait" in textos and "wait(1)" not in textos    # solo el nombre de la accion, sin argumentos


def test_inspect_criatura_sin_accion_todavia():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CRE)); world.add_creature(c, 0, 0)
    textos = " | ".join(_texts(inspect_lines(("creature", c), world)))
    assert "aun no actua" in textos


def test_inspect_terreno_recurso_en_texto():
    world = World(Grid(3, 3, grass))
    lines = inspect_lines(("tile", 0, 0), world)
    assert all(o[0] != "bar" for o in lines)
    assert any("Recurso: 100/100" in o[1] for o in lines if o[0] == "line")


def test_inspect_criatura_municion_solo_si_usa_arma():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CRE)); world.add_creature(c, 0, 0)
    assert all("Municion" not in t for t in _texts(inspect_lines(("creature", c), world)))


def test_inspect_criatura_incubando():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CRE)); world.add_creature(c, 0, 0)
    otra = compile_creature(CRE.replace("Runner", "Clicker"))
    c.bite_timer = 4; c.pending_species = otra
    textos = " | ".join(_texts(inspect_lines(("creature", c), world)))
    assert "incubando 4" in textos and "Clicker" in textos


def test_inspect_memoria_capada():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CRE)); world.add_creature(c, 0, 0)
    c.variables = {f"v{i}": i for i in range(MAX_VARS + 3)}
    textos = _texts(inspect_lines(("creature", c), world))
    assert any("mas" in t for t in textos)                         # "...+k mas"


def test_inspect_objeto_muestra_reserva_y_extra():
    world = World(Grid(3, 3, grass))
    especie = compile_creature(CRE)
    world.grid.cell_at(2, 2).occupant = Corpse(especie)            # cadáver con raise_timer
    textos = " | ".join(_texts(inspect_lines(("tile", 2, 2), world)))
    assert "Corpse" in textos and "Reserva" in textos and "reanima" in textos


def test_inspect_terreno_vacio():
    world = World(Grid(3, 3, grass))
    apply_spores(world.grid.terrain_at(1, 1))
    textos = " | ".join(_texts(inspect_lines(("tile", 1, 1), world)))
    assert "Grass" in textos and "Esporas" in textos
