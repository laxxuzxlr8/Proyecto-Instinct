from language.compiler import compile_creature
from world.entities import Entity, Terrain, Object, Creature, Barricade, Refugio, Hive

SPECIES_SRC = (
    "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\n"
    "start:\nwait(1)\ngoto start\n"
)


def make_species():
    return compile_creature(SPECIES_SRC)


def test_terrain_reserva_y_regeneracion():
    t = Terrain("Grass", ".", 100, 2)
    assert t.reserve == 100
    assert t.walkable is True
    t.damage(10)
    assert t.reserve == 90
    t.regenerate()
    assert t.reserve == 92
    t.reserve = 99
    t.regenerate()
    assert t.reserve == 100      # no pasa del maximo


def test_object_no_regenera_ni_se_pisa():
    o = Object("Rock", "#", 100)
    assert o.reserve == 100
    assert o.walkable is False
    assert not hasattr(o, "regenerate")


def test_creature_usa_los_datos_de_la_especie():
    c = Creature(make_species())
    assert c.name == "Uruk"
    assert c.faction == "isengard"
    assert c.vision == 6
    assert c.lifespan == 400
    assert c.health == 80
    assert c.age == 0
    assert c.walkable is False


def test_terrain_walkable_por_defecto_y_configurable():
    assert Terrain("Grass", ".", 100, 2).walkable is True
    agua = Terrain("Water", "~", 100, 2, walkable=False)
    assert agua.walkable is False


def test_clone_de_terrain_conserva_walkable():
    agua = Terrain("Water", "~", 100, 2, walkable=False)
    assert agua.clone().walkable is False


def test_creature_hereda_ammo_de_la_especie():
    species = compile_creature(
        "creature Marksman\nfaction hunters\nhealth 80\nvision 4\nlifespan 400\n"
        "ammo 7\nstart:\nwait(1)\ngoto start\n")
    assert Creature(species).ammo == 7


def test_creature_sin_ammo_arranca_a_cero():
    assert Creature(make_species()).ammo == 0


def test_creature_health_es_la_reserva():
    c = Creature(make_species())
    c.damage(30)
    assert c.health == 50
    assert c.reserve == 50
    c.health = 10
    assert c.reserve == 10


def test_polimorfismo_de_entidades():
    entidades = [Terrain("Grass", ".", 100, 2), Object("Rock", "#", 100), Creature(make_species())]
    for e in entidades:
        assert isinstance(e, Entity)
        e.damage(1)
        assert isinstance(e.name, str)


def test_terrain_has_neutral_move_noise():
    t = Terrain("Grass", ".", 100, 2)
    assert t.move_noise == 1


def test_terrain_defaults_de_ruido_y_ocultacion():
    t = Terrain("Grass", ".", 100, 2)
    assert t.move_noise == 1 and t.conceals is False


def test_terrain_atributos_explicitos_y_clone():
    cover = Terrain("Cover", '"', 0, 0, move_noise=0, conceals=True)
    assert cover.move_noise == 0 and cover.conceals is True
    gemelo = cover.clone()
    assert gemelo.move_noise == 0 and gemelo.conceals is True
    assert gemelo.name == "Cover" and gemelo.char == '"'


def test_creature_exposes_hearing():
    sp = make_species()                 # vision 6, sin hearing -> hearing = 6
    assert Creature(sp).hearing == 6
    loud = compile_creature(
        "creature Clicker\nfaction cordyceps\nhealth 90\nvision 1\nhearing 8\n"
        "lifespan 400\nstart:\n    wait(1)\n")
    assert Creature(loud).hearing == 8


def test_terrain_infectable_por_defecto_y_clone():
    t = Terrain("Asphalt", ",", 100, 0)
    assert t.infectable is True
    seguro = Terrain("Shelter", "_", 100, 2, infectable=False)
    assert seguro.infectable is False
    assert seguro.clone().infectable is False


def test_terrain_on_tick_base_regenera_y_no_cambia_layout():
    t = Terrain("Asphalt", ",", 100, 2)
    t.damage(10)                 # 90
    assert t.on_tick(world=None, x=0, y=0) is None
    assert t.reserve == 92


def test_creature_infected_se_siembra_de_la_especie_y_es_mutable():
    humano = make_species()                 # sin 'infected' -> 0
    assert Creature(humano).infected == 0
    inf = compile_creature(
        "creature Runner\nfaction cordyceps\nhealth 40\nvision 7\nlifespan 200\n"
        "infected 1\nstart:\n    wait(1)\n")
    c = Creature(inf)
    assert c.infected == 1
    c.infected = 0                          # estado individual, se puede cambiar
    assert c.infected == 0


def test_object_on_tick_base_no_hace_nada():
    o = Object("Rock", "#", 100)
    assert o.on_tick(world=None, x=0, y=0) is None


def test_creature_convert_to_cambia_especie_en_el_sitio():
    humano = compile_creature(
        "creature Soldier\nfaction fireflies\nhealth 50\nvision 5\nlifespan 100\n"
        "start:\n    wait(1)\n")
    monstruo = compile_creature(
        "creature Runner\nfaction cordyceps\nhealth 40\nvision 7\nlifespan 200\n"
        "infected 1\nstart:\n    wait(1)\n")
    c = Creature(humano)
    c.health = 30
    c.variables = {"x": 1}
    c.bite_timer = 1
    c.pending_species = monstruo
    c.convert_to(monstruo)
    assert c.species is monstruo
    assert c.faction == "cordyceps" and c.vision == 7     # properties siguen a la especie
    assert c.infected == 1 and c.pc == 0 and c.variables == {}
    assert c.bite_timer == 0 and c.pending_species is None
    assert c.health == 30                                  # conserva su vida


def test_corpse_cuenta_y_senala_reanimacion():
    from world.entities import Corpse
    sp = make_species()
    c = Corpse(sp, raise_timer=2)
    assert c.name == "Corpse" and c.char == "%" and c.walkable is False
    assert c.on_tick(world=None, x=3, y=4) is None       # 2 -> 1
    assert c.on_tick(world=None, x=3, y=4) == [(3, 4, sp)]  # 1 -> 0: reanima


def test_barricade_tiene_nombre_char_y_reserva():
    b = Barricade(20)
    assert b.name == "Barricade" and b.char == "="
    assert b.reserve == 20 and b.resource_max == 20
    assert b.walkable is False          # bloquea el paso como cualquier Object
    assert b.on_tick(None, 0, 0) is None  # muro inerte: sin comportamiento por tick


def test_object_owner_por_defecto_none():
    assert Object("Rock", "#", 100).owner is None


def test_refugio_y_hive_tienen_dueno_de_faccion():
    assert Refugio().owner == "fireflies"
    assert Hive().owner == "cordyceps"


def test_el_clon_conserva_el_dueno():
    assert Refugio().clone().owner == "fireflies"
    assert Hive().clone().owner == "cordyceps"


def test_creature_arranca_sin_ultima_accion():
    c = Creature(make_species())
    assert c.last_action is None


def test_convert_to_resetea_last_action():
    humano = compile_creature(
        "creature A\nfaction fireflies\nhealth 50\nvision 5\nlifespan 100\nstart:\n    wait(1)\n")
    monstruo = compile_creature(
        "creature B\nfaction cordyceps\nhealth 40\nvision 7\nlifespan 200\ninfected 1\nstart:\n    wait(1)\n")
    c = Creature(humano)
    c.last_action = humano.program.instructions[0]
    c.convert_to(monstruo)
    assert c.last_action is None
