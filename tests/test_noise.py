from types import SimpleNamespace


def _fake(move_noise=1):
    terrain = SimpleNamespace(move_noise=move_noise)
    grid = SimpleNamespace(terrain_at=lambda x, y: terrain)
    world = SimpleNamespace(grid=grid)
    creature = SimpleNamespace(x=0, y=0)
    return creature, world


def test_roar_loudness_constant():
    from runtime.noise import ROAR_LOUDNESS
    assert ROAR_LOUDNESS == 8


def test_move_noise_scales_with_speed_and_terrain():
    from runtime.noise import NOISE
    c, w = _fake(move_noise=1)
    assert NOISE["move"](c, w, [0, 0, 2]) == 4          # 2 * speed(2) * 1
    c, w = _fake(move_noise=2)
    assert NOISE["move"](c, w, [0, 0, 2]) == 8          # asfalto x2 (futuro)


def test_attack_noise_is_fixed():
    from runtime.noise import NOISE
    c, w = _fake()
    assert NOISE["attack"](c, w, [1, 0, 5]) == 3
