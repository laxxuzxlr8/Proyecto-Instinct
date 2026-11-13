from app.main import build_demo_world


def test_build_demo_world_monta_el_mundo():
    world = build_demo_world()
    assert world.grid.width == 13 and world.grid.height == 7   # mapa Arena
    assert len(world.creatures) >= 2                            # criaturas de demo colocadas
