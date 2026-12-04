import pytest

from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature, Corpse, RAISE_TICKS
from world.grid import Grid
from world.world import World


def asphalt():
    return Terrain("Asphalt", ",", 100, 0)


def _species(name="Runner", faction="cordyceps", infected=1, health=40):
    flag = f"infected {infected}\n" if infected else ""
    return compile_creature(
        f"creature {name}\nfaction {faction}\nhealth {health}\nvision 3\nlifespan 400\n{flag}"
        "start:\n    wait(1)\n")


def make(w=3, h=3, seed=0):
    return World(Grid(w, h, asphalt), seed=seed)


def test_corpse_tiene_reserva_destruible_con_coste():
    w = make()
    corpse = Corpse(_species())
    assert corpse.reserve == 20                 # coste real, no 1 HP
    corpse.damage(8)
    assert corpse.reserve == 12                 # un golpe pequeño no lo destruye
    w.grid.cell_at(1, 1).occupant = corpse
    corpse.damage(12)                           # acumular hasta agotar
    w.cull_dead_objects()
    assert w.grid.occupant_at(1, 1) is None     # destruido -> no reanimará


def test_tick_objects_reanima_un_cadaver_agotado():
    w = make()
    sp = _species()
    w.grid.cell_at(1, 1).occupant = Corpse(sp, raise_timer=1)
    w.tick_objects()                       # 1 -> 0: reanima
    nuevo = w.grid.occupant_at(1, 1)
    assert isinstance(nuevo, Creature)
    assert nuevo in w.creatures
    assert nuevo.species is sp and nuevo.health == 40


def test_tick_objects_no_toca_cadaver_que_aun_cuenta():
    w = make()
    corpse = Corpse(_species(), raise_timer=3)
    w.grid.cell_at(0, 0).occupant = corpse
    w.tick_objects()
    assert w.grid.occupant_at(0, 0) is corpse and corpse.raise_timer == 2


def test_kill_creature_humano_matado_por_cordyceps_deja_cadaver():
    w = make()
    cordyceps = Creature(_species(name="Runner", infected=1))
    humano = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    w.add_creature(humano, 1, 1)
    w.kill_creature(humano, killer=cordyceps)
    assert humano not in w.creatures
    corpse = w.grid.occupant_at(1, 1)
    assert isinstance(corpse, Corpse) and corpse.species_to_raise is cordyceps.species


def test_kill_creature_sin_killer_no_deja_cadaver():
    w = make()
    humano = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    w.add_creature(humano, 1, 1)
    w.kill_creature(humano)                    # muerte natural / esporas / ictus
    assert w.grid.occupant_at(1, 1) is None


def test_kill_creature_cordyceps_no_deja_cadaver():
    w = make()
    atacante = Creature(_species(name="Runner", infected=1))
    victima = Creature(_species(name="Clicker", infected=1))
    w.add_creature(victima, 2, 2)
    w.kill_creature(victima, killer=atacante)  # la víctima ya era cordyceps
    assert w.grid.occupant_at(2, 2) is None


def test_strike_mortal_de_cordyceps_deja_cadaver():
    from catalog.actions import Attack
    w = make()
    cordyceps = Creature(_species(name="Runner", infected=1, health=40))
    humano = Creature(_species(name="Soldier", faction="fireflies", infected=0, health=5))
    w.add_creature(cordyceps, 1, 1)
    w.add_creature(humano, 2, 1)
    Attack().apply(cordyceps, w, [1, 0, 50], None)     # golpe mortal a la derecha
    assert humano not in w.creatures
    assert isinstance(w.grid.occupant_at(2, 1), Corpse)


def test_convert_to_adopta_el_nombre_de_la_nueva_especie():
    victima = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    assert victima.name == "Soldier"
    victima.convert_to(_species(name="Runner"))
    assert victima.name == "Runner"               # ya no arrastra el nombre viejo


def test_advance_infections_convierte_al_expirar_el_contador():
    w = make()
    monstruo = _species(name="Runner", infected=1)
    victima = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    victima.bite_timer = 1
    victima.pending_species = monstruo
    w.add_creature(victima, 1, 1)
    w.advance_infections()                      # 1 -> 0: convierte
    assert victima.species is monstruo and victima.infected == 1
    assert victima.bite_timer == 0


def test_advance_infections_solo_descuenta_si_aun_incuba():
    w = make()
    victima = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    victima.bite_timer = 3
    victima.pending_species = _species()
    w.add_creature(victima, 1, 1)
    w.advance_infections()
    assert victima.bite_timer == 2 and victima.species.name == "Soldier"


def test_try_bite_arranca_incubacion_y_avisa():
    import world.world as W
    w = make(seed=1)
    atacante = Creature(_species(name="Runner", infected=1))
    victima = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    w.add_creature(victima, 1, 1)
    original = W.BITE_CHANCE
    W.BITE_CHANCE = 1.0                        # fuerza la mordida
    try:
        w.try_bite(atacante, victima)
    finally:
        W.BITE_CHANCE = original
    assert victima.bite_timer == W.INCUBATION_TICKS
    assert victima.pending_species is atacante.species
    assert any("mord" in text for (_name, text) in w.log)


def test_cobijo_reduce_mucho_la_mordida():
    import world.world as W
    # Tirada fija entre BITE_CHANCE_SHELTERED (0.05) y BITE_CHANCE (0.3): bajo cobijo
    # NO muerde; a la intemperie, la misma tirada sí.
    w = make()
    atacante = Creature(_species(name="Runner", infected=1))
    cobijada = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    w.add_creature(cobijada, 1, 1)
    w.grid.terrain_at(1, 1).shelter_projected = True
    w.rng.random = lambda: 0.1
    w.try_bite(atacante, cobijada)
    assert cobijada.bite_timer == 0                     # 0.1 >= 0.05 -> no muerde

    w2 = make()
    expuesta = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    w2.add_creature(expuesta, 1, 1)
    w2.rng.random = lambda: 0.1
    w2.try_bite(atacante, expuesta)
    assert expuesta.bite_timer == W.INCUBATION_TICKS    # 0.1 < 0.3 -> muerde


def test_try_bite_no_re_muerde_a_quien_ya_incuba():
    w = make()
    atacante = Creature(_species(name="Runner", infected=1))
    victima = Creature(_species(name="Soldier", faction="fireflies", infected=0))
    victima.bite_timer = 2
    primera = _species(name="Clicker", infected=1)
    victima.pending_species = primera
    w.add_creature(victima, 1, 1)
    w.try_bite(atacante, victima)
    assert victima.bite_timer == 2 and victima.pending_species is primera


def test_strike_no_mortal_de_cordyceps_muerde_al_humano():
    from catalog.actions import Consume
    import world.world as W
    w = make()
    cordyceps = Creature(_species(name="Runner", infected=1))
    humano = Creature(_species(name="Soldier", faction="fireflies", infected=0, health=50))
    w.add_creature(cordyceps, 1, 1)
    w.add_creature(humano, 2, 1)
    original = W.BITE_CHANCE
    W.BITE_CHANCE = 1.0
    try:
        Consume().apply(cordyceps, w, [1, 0, 5, 0], None)   # daño 5: sobrevive
    finally:
        W.BITE_CHANCE = original
    assert humano in w.creatures and humano.bite_timer == W.INCUBATION_TICKS


def test_integracion_cadaver_reanima_tras_la_muerte_en_combate():
    from runtime.simulation import Simulation
    w = make(5, 1)
    cordyceps = Creature(_species(name="Runner", infected=1, health=40))
    humano = Creature(_species(name="Soldier", faction="fireflies", infected=0, health=3))
    w.add_creature(cordyceps, 0, 0)
    w.add_creature(humano, 1, 0)
    w.kill_creature(humano, killer=cordyceps)          # muere en combate -> cadáver
    assert isinstance(w.grid.occupant_at(1, 0), Corpse)
    Simulation(w).run(RAISE_TICKS)                     # pasa el tiempo suficiente
    reanimado = w.grid.occupant_at(1, 0)
    assert isinstance(reanimado, Creature) and reanimado.species.name == "Runner"
