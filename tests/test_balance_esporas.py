"""Tests de cota del balance de esporas: que la contaminación quede acotada a una
fuente viva (el Hive) y se reseque sola cuando esta muere, sin inundar el mapa."""
from world.entities import Terrain, Hive, Creature, apply_spores
from world.grid import Grid
from world.world import World
from runtime.simulation import Simulation
from language.compiler import compile_creature


def _cargar(nombre):
    with open(f"creatures/{nombre}.ins", encoding="utf-8") as f:
        return compile_creature(f.read())


def grass():
    return Terrain("Grass", ".", 100, 2)


def _contar_esporas(world):
    return sum(1 for y in range(world.grid.height) for x in range(world.grid.width)
               if world.grid.terrain_at(x, y).spores is not None)


def test_project_object_fields_apaga_reinforced_sin_fuente():
    w = World(Grid(3, 3, grass))
    apply_spores(w.grid.terrain_at(0, 0))
    w.grid.terrain_at(0, 0).spores.reinforced = True   # como si una fuente la hubiera reforzado
    w.project_object_fields()                          # no hay Hive: debe quedar apagada
    assert w.grid.terrain_at(0, 0).spores.reinforced is False


def test_project_object_fields_el_hive_reforza_su_radio():
    w = World(Grid(5, 5, grass))
    w.grid.cell_at(2, 2).occupant = Hive(spread_radius=1)
    w.project_object_fields()
    assert w.grid.terrain_at(2, 2).spores is None              # la suya no
    assert w.grid.terrain_at(1, 2).spores.reinforced is True   # vecina reforzada


def test_esporas_acotadas_a_un_hive_en_campo_abierto():
    w = World(Grid(15, 15, grass), seed=0)
    w.grid.cell_at(7, 7).occupant = Hive(spread_radius=2)
    Simulation(w).run(70)
    # el radio 2 + el borde de propagación se estabiliza en un blob ~7x7 (~46 casillas);
    # cota que SÍ falla si la contaminación se desboca por el mapa 15x15 (225 casillas).
    assert _contar_esporas(w) <= 60


def test_las_esporas_se_resecan_al_morir_el_hive():
    w = World(Grid(11, 11, grass), seed=0)
    hive = Hive(spread_radius=2)
    w.grid.cell_at(5, 5).occupant = hive
    Simulation(w).run(20)
    assert _contar_esporas(w) > 0                 # hay zona contaminada
    hive.reserve = 0                              # derriban el nido
    w.cull_dead_objects()
    Simulation(w).run(20)                         # sin fuente, debe resecarse
    assert _contar_esporas(w) == 0


def test_humo_brote_sin_errores_de_runtime():
    w = World(Grid(12, 12, grass), seed=1)
    w.grid.cell_at(6, 6).occupant = Hive(spread_radius=2)
    Simulation(w).run(90)
    assert w.errors == []                          # el bucle de terreno/objetos corre sin reventar


def _cuenta(w, faccion):
    return sum(1 for c in w.creatures if c.faction == faccion)


def test_el_brote_dispara_la_infeccion_pero_es_frenable():
    sp = {n: _cargar(n) for n in ("runner", "stalker", "soldier", "scout", "scavenger")}
    w = World(Grid(20, 20, grass), seed=3)
    w.grid.cell_at(6, 10).occupant = Hive(spread_radius=2)
    for (x, y) in ((9, 9), (9, 11)):
        w.add_creature(Creature(sp["runner"]), x, y)
    w.add_creature(Creature(sp["stalker"]), 10, 10)
    for especie, x, y in (("soldier", 13, 9), ("soldier", 13, 11), ("scout", 14, 10),
                          ("scavenger", 15, 9), ("soldier", 12, 10)):
        w.add_creature(Creature(sp[especie]), x, y)

    sim = Simulation(w)
    previas = _cuenta(w, "cordyceps")
    disparo = False
    for _ in range(60):
        sim.run(1)
        ahora = _cuenta(w, "cordyceps")
        if ahora > previas:            # los cordyceps NO se reproducen: crecer = conversion/reanimacion
            disparo = True
        previas = ahora

    assert disparo                                  # la infeccion dispara de verdad
    assert _cuenta(w, "fireflies") >= 1             # pero es frenable: algun humano sobrevive
    assert _contar_esporas(w) <= 60                 # regresion 5a: esporas acotadas
    assert w.errors == []
