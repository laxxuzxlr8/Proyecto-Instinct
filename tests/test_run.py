from loading.library import load_directory
from run import build_demo_world


def test_build_demo_world_coloca_la_demo_sin_chocar():
    # Regresión: las colocaciones hardcodeadas chocaban con objetos del mapa
    # actual (ValueError: casilla ocupada). La demo debe plantar sus 6 criaturas
    # (las tres facciones) en casillas libres, nunca reventar.
    library, _ = load_directory()
    world = build_demo_world(library)
    assert len(world.creatures) == 6
    assert {c.faction for c in world.creatures} == {"cordyceps", "fireflies", "hunters"}
