from language.compiler import compile_creature
from world.entities import Terrain, Creature
from world.grid import Grid
from world.world import World

SPECIES_SRC = (
    "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\n"
    "start:\nwait(1)\ngoto start\n"
)


def grass():
    return Terrain("Grass", ".", 100, 2)


def make_world(w=3, h=3, seed=0):
    return World(Grid(w, h, grass), seed=seed)


def species():
    return compile_creature(SPECIES_SRC)


def test_world_arranca_vacio_con_generador_sembrado():
    w = make_world()
    assert w.creatures == []
    assert w.tick == 0
    assert w.sounds_prev == [] and w.sounds_current == [] and w.log == []
    # mismo seed -> misma secuencia (simulación repetible)
    assert make_world(seed=7).rng.randint(0, 99) == make_world(seed=7).rng.randint(0, 99)


def test_add_y_remove_creature():
    w = make_world()
    c = Creature(species())
    w.add_creature(c, 1, 1)
    assert c in w.creatures
    assert w.grid.occupant_at(1, 1) is c
    w.remove_creature(c)
    assert c not in w.creatures
    assert w.grid.occupant_at(1, 1) is None


def test_spawn_crea_cria_colocada_con_su_vida():
    w = make_world()
    child = w.spawn(species(), 2, 2, health=30)
    assert child in w.creatures
    assert w.grid.occupant_at(2, 2) is child
    assert child.health == 30
    assert child.variables == {} and child.age == 0 and child.pc == 0


def test_record_roar_y_log_say():
    from runtime.noise import ROAR_LOUDNESS
    w = make_world()
    c = Creature(species())
    w.add_creature(c, 0, 0)
    w.record_roar(c, "AWOOO")
    w.log_say(c, "hola")
    assert w.sounds_current == [(0, 0, ROAR_LOUDNESS, "AWOOO", "roar")]
    assert w.log == [("Uruk", "hola")]
    # el rugido también se anota en el feed (evento de tipo "roar")
    roars = [(name, text) for (_t, kind, name, text) in w.events if kind == "roar"]
    assert roars == [("Uruk", "rugió: AWOOO")]


def test_record_shot_emite_sonido_fuerte_de_kind_shoot():
    from runtime.noise import SHOOT_LOUDNESS
    w = make_world()
    c = Creature(species())
    w.add_creature(c, 1, 2)
    w.record_shot(c)
    assert w.sounds_current == [(1, 2, SHOOT_LOUDNESS, "", "shoot")]
    assert SHOOT_LOUDNESS == 15


def test_emit_sound_accumulates_in_current():
    w = make_world()
    w.emit_sound(1, 2, 5, "", "move")
    assert w.sounds_current == [(1, 2, 5, "", "move")]


def test_swap_sounds_moves_current_to_prev():
    w = make_world()
    w.emit_sound(0, 0, 4, "", "attack")
    w.swap_sounds()
    assert w.sounds_prev == [(0, 0, 4, "", "attack")]
    assert w.sounds_current == []


def test_events_unifica_say_y_error_en_orden():
    w = make_world()
    c = Creature(species())
    w.add_creature(c, 0, 0)
    w.log_say(c, "hola")
    w.log_error(c, "boom")
    assert w.events == [(0, "say", "Uruk", "hola"), (0, "error", "Uruk", "boom")]  # con tick
    assert w.log == [("Uruk", "hola")]       # vista derivada
    assert w.errors == [("Uruk", "boom")]    # vista derivada


def test_build_barricade_coloca_el_ocupante():
    from world.entities import Barricade
    w = make_world(5, 5)
    w.build_barricade(3, 2, 20)
    occ = w.grid.occupant_at(3, 2)
    assert isinstance(occ, Barricade) and occ.reserve == 20


def test_barricada_derribada_a_cero_se_limpia():
    from world.entities import Barricade
    w = make_world(5, 5)
    w.build_barricade(3, 2, 20)
    w.grid.occupant_at(3, 2).damage(20)     # derribada a reserve 0
    w.cull_dead_objects()
    assert w.grid.occupant_at(3, 2) is None
