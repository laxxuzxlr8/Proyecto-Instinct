from world.entities import (Terrain, SporeContamination, Creature,
                            TERRAIN_MODIFIERS, apply_spores, apply_shelter)
from world.grid import Grid
from world.world import World
from language.compiler import compile_creature


def _especie(infected):
    flag = f"infected {infected}\n" if infected else ""
    return compile_creature(
        f"creature C\nfaction f\nhealth 40\nvision 3\nlifespan 400\n{flag}"
        "start:\n    wait(1)\n")


def _suelo():
    return Terrain("Asphalt", ",", 100, 0)


def test_apply_shelter_marca_flag_e_inmuniza():
    t = _suelo()
    apply_shelter(t)
    assert t.is_shelter is True
    assert t.infectable is True          # 'infectable' crudo NO se toca
    assert t.infectable_now is False     # la inmunidad se calcula vía is_sheltered


def test_apply_spores_pone_componente():
    t = _suelo()
    apply_spores(t)
    assert isinstance(t.spores, SporeContamination)


def test_registro_de_modificadores():
    assert TERRAIN_MODIFIERS["*"] is apply_spores
    assert TERRAIN_MODIFIERS["_"] is apply_shelter


def test_display_char_prioriza_el_modificador():
    t = _suelo()
    assert t.display_char == ","
    apply_spores(t)
    assert t.display_char == "*"
    limpio = _suelo(); apply_shelter(limpio)
    assert limpio.display_char == "_"


def test_damage_enruta_a_las_esporas_si_las_hay():
    t = _suelo(); apply_spores(t)
    t.spores.density = 10
    t.damage(4)
    assert t.spores.density == 6
    assert t.reserve == 100          # el suelo intacto


def test_damage_va_al_suelo_sin_esporas():
    t = _suelo()
    t.damage(30)
    assert t.reserve == 70


def test_active_reserve_refleja_la_superficie_activa():
    t = _suelo()
    assert t.active_reserve == 100
    apply_spores(t); t.spores.density = 42
    assert t.active_reserve == 42


def test_clone_arrastra_is_shelter_pero_no_spores():
    t = _suelo(); apply_shelter(t); apply_spores(t)
    g = t.clone()
    assert g.is_shelter is True and g.infectable_now is False
    assert g.shelter_projected is False  # el proyectado es transitorio, no se clona
    assert g.spores is None


def test_spores_danan_humano_y_curan_infectado():
    w = World(Grid(3, 3, _suelo))
    apply_spores(w.grid.terrain_at(1, 1))
    humano = Creature(_especie(0)); w.add_creature(humano, 1, 1)
    w.grid.terrain_at(1, 1).on_tick(w, 1, 1)
    assert humano.health == 40 - SporeContamination.DAMAGE
    w2 = World(Grid(3, 3, _suelo))
    apply_spores(w2.grid.terrain_at(1, 1))
    inf = Creature(_especie(1)); w2.add_creature(inf, 1, 1)
    w2.grid.terrain_at(1, 1).on_tick(w2, 1, 1)
    assert inf.health == 40 + SporeContamination.HEAL


def test_spores_matan_al_humano_sin_vida():
    w = World(Grid(3, 3, _suelo))
    apply_spores(w.grid.terrain_at(1, 1))
    humano = Creature(_especie(0)); humano.health = SporeContamination.DAMAGE
    w.add_creature(humano, 1, 1)
    w.grid.terrain_at(1, 1).on_tick(w, 1, 1)
    assert humano not in w.creatures and w.grid.occupant_at(1, 1) is None


def test_on_tick_limpia_cuando_la_densidad_se_agota():
    w = World(Grid(3, 3, _suelo))
    t = w.grid.terrain_at(0, 0); apply_spores(t)
    t.spores.density = -10          # combatidas por debajo del regen
    assert t.on_tick(w, 0, 0) == [("clean", 0, 0)]


def test_on_tick_siembra_una_vecina():
    w = World(Grid(3, 3, _suelo), seed=1)
    t = w.grid.terrain_at(1, 1); apply_spores(t)
    t.spores.reinforced = True                   # una fuente la mantiene (solo reforzadas propagan)
    t.spores.SPREAD_CHANCE = 1.0                 # fuerza la siembra (instancia)
    ops = t.on_tick(w, 1, 1)
    assert len(ops) == 1 and ops[0][0] == "contaminate"
    _tag, nx, ny = ops[0]
    assert max(abs(nx - 1), abs(ny - 1)) == 1


def test_on_tick_no_siembra_sobre_refugio():
    def shelter_floor():
        t = Terrain("Asphalt", ",", 100, 0); apply_shelter(t); return t
    w = World(Grid(3, 3, shelter_floor), seed=1)
    t = w.grid.terrain_at(1, 1)
    t.is_shelter = False; t.infectable = True    # solo la del centro es contaminable
    apply_spores(t); t.spores.reinforced = True  # reforzada: aun así no hay vecina válida
    t.spores.SPREAD_CHANCE = 1.0
    assert t.on_tick(w, 1, 1) is None            # las vecinas son refugio (no infectable)


def test_end_of_tick_aplica_esporas_a_quien_esta_encima():
    w = World(Grid(2, 1, _suelo))
    apply_spores(w.grid.terrain_at(0, 0))
    apply_spores(w.grid.terrain_at(1, 0))
    humano = Creature(_especie(0)); w.add_creature(humano, 0, 0)
    inf = Creature(_especie(1)); w.add_creature(inf, 1, 0)
    w.end_of_tick()                                  # -1 por envejecer + efecto esporas
    assert humano.health == 40 - 1 - SporeContamination.DAMAGE
    assert inf.health == 40 - 1 + SporeContamination.HEAL


def test_end_of_tick_propaga_y_limpia():
    w = World(Grid(3, 3, _suelo), seed=1)
    t = w.grid.terrain_at(1, 1); apply_spores(t)
    t.spores.reinforced = True                   # una fuente la mantiene (solo reforzadas propagan)
    t.spores.SPREAD_CHANCE = 1.0
    w.tick_terrain()
    contaminadas = sum(1 for y in range(3) for x in range(3)
                       if w.grid.terrain_at(x, y).spores is not None)
    assert contaminadas >= 2                         # la original + al menos una sembrada
    w2 = World(Grid(1, 1, _suelo))
    tt = w2.grid.terrain_at(0, 0); apply_spores(tt); tt.spores.density = -10
    w2.tick_terrain()
    assert tt.spores is None                         # densidad agotada -> limpiada


def _mundo_1x1():
    return World(Grid(1, 1, lambda: Terrain("Grass", ".", 100, 2)))


def test_esporas_no_reforzadas_decaen_y_se_limpian():
    w = _mundo_1x1()
    apply_spores(w.grid.terrain_at(0, 0))
    spores = w.grid.terrain_at(0, 0).spores
    spores.reinforced = False
    spores.density = 10
    assert spores.on_tick(w, 0, 0) is None        # 10 - DECAY(8) = 2, sigue viva
    assert spores.density == 2
    assert spores.on_tick(w, 0, 0) == [("clean", 0, 0)]   # 2 - 8 <= 0, se limpia


def test_esporas_reforzadas_regeneran():
    w = _mundo_1x1()
    apply_spores(w.grid.terrain_at(0, 0))
    spores = w.grid.terrain_at(0, 0).spores
    spores.reinforced = True
    spores.density = 50
    spores.on_tick(w, 0, 0)
    assert spores.density == 55                   # 50 + REGEN(5)


def test_solo_las_reforzadas_propagan():
    w = World(Grid(3, 3, lambda: Terrain("Grass", ".", 100, 2)), seed=1)
    apply_spores(w.grid.terrain_at(1, 1))
    spores = w.grid.terrain_at(1, 1).spores
    spores.density = 50
    spores.reinforced = False
    spores.SPREAD_CHANCE = 1.0                     # aunque el azar diera verde...
    assert spores.on_tick(w, 1, 1) is None         # ...sin refuerzo no propaga


def test_is_sheltered_y_infectable_now():
    t = _suelo()
    assert t.is_sheltered is False and t.infectable_now is True
    t.shelter_projected = True                     # proyectado por un refugio
    assert t.is_sheltered is True and t.infectable_now is False
    t.shelter_projected = False
    t.is_shelter = True                            # o baqueado por el mapa ('_')
    assert t.is_sheltered is True and t.infectable_now is False
