from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from runtime.perceptions import PERCEPTIONS_TABLE as P


def grass():
    return Terrain("Grass", ".", 100, 2)


def spec(name="Uruk", faction="isengard", vision=3):
    src = (f"creature {name}\nfaction {faction}\nhealth 80\nvision {vision}\n"
           "lifespan 400\nstart:\nwait(1)\ngoto start\n")
    return compile_creature(src)


def make():
    w = World(Grid(7, 7, grass))
    me = Creature(spec())
    w.add_creature(me, 3, 3)
    return w, me


def test_percepcion_ammo_lee_el_valor_actual():
    w, me = make()
    assert P["ammo"](me, w) == 0      # default
    me.ammo = 3
    assert P["ammo"](me, w) == 3


def test_reserve_here_refleja_las_esporas_si_contaminada():
    from world.entities import apply_spores
    w, me = make()
    assert P["reserve_here"](me, w) == 100          # suelo limpio
    t = w.grid.terrain_at(me.x, me.y)
    apply_spores(t); t.spores.density = 37
    assert P["reserve_here"](me, w) == 37


def test_in_shelter_refleja_la_casilla():
    w, me = make()
    assert P["in_shelter"](me, w) == 0
    w.grid.terrain_at(me.x, me.y).is_shelter = True
    assert P["in_shelter"](me, w) == 1


def test_percepciones_propias():
    w, me = make()
    assert P["health"](me, w) == 80
    assert P["x"](me, w) == 3 and P["y"](me, w) == 3
    assert P["species"](me, w) == "Uruk"
    assert P["faction"](me, w) == "isengard"
    assert P["vision"](me, w) == 3
    assert P["terrain_here"](me, w) == "Grass"
    assert P["reserve_here"](me, w) == 100


def test_percepciones_de_mundo():
    w, me = make()
    assert P["width"](me, w) == 7 and P["height"](me, w) == 7
    assert P["tick"](me, w) == 0
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 5, 3)
    assert P["total_creatures"](me, w) == 1      # sin contarse
    assert P["total_allies"](me, w) == 0
    assert P["total_enemies"](me, w) == 1


def test_random_usa_el_generador_sembrado():
    w, me = make()
    valores = {P["random"](me, w) for _ in range(20)}
    assert all(0 <= v <= 99 for v in valores)
    assert len(valores) > 1                      # cambia entre lecturas


def test_cercanos_cuentan_dentro_de_vision():
    w, me = make()
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 4, 3)   # dist 1
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 6, 6)   # dist 3
    w.add_creature(Creature(spec(faction="isengard")), 2, 3)              # aliado dist 1
    w.grid.cell_at(3, 4).occupant = Object("Rock", "#", 100)             # objeto dist 1
    assert P["enemies_near"](me, w) == 2
    assert P["allies_near"](me, w) == 1
    assert P["objects_near"](me, w) == 1


def test_enemigo_mas_cercano_direccion_y_distancia():
    w, me = make()
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 5, 3)   # a la derecha, dist 2
    assert P["enemy_dist"](me, w) == 2
    assert P["enemy_dx"](me, w) == 1 and P["enemy_dy"](me, w) == 0


def test_sin_enemigo_visible_devuelve_menos_uno_y_cero():
    w, me = make()
    assert P["enemy_dist"](me, w) == -1
    assert P["enemy_dx"](me, w) == 0 and P["enemy_dy"](me, w) == 0


def test_empate_es_determinista():
    w, me = make()
    # dos enemigos a la misma distancia (1): se elige siempre el mismo
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 4, 3)
    w.add_creature(Creature(spec(name="Ent", faction="fangorn")), 2, 3)
    d1 = (P["enemy_dx"](me, w), P["enemy_dy"](me, w))
    d2 = (P["enemy_dx"](me, w), P["enemy_dy"](me, w))
    assert d1 == d2


def test_enemy_infected_mira_al_enemigo_mas_cercano():
    w, me = make()
    enemigo = Creature(spec(name="Bicho", faction="cordyceps"))
    enemigo.infected = 1
    w.add_creature(enemigo, 4, 3)               # adyacente, otra facción
    assert P["enemy_infected"](me, w) == 1


def test_enemy_infected_cero_si_el_enemigo_no_esta_infectado():
    w, me = make()
    enemigo = Creature(spec(name="Humano", faction="fireflies"))
    w.add_creature(enemigo, 4, 3)
    assert P["enemy_infected"](me, w) == 0


def test_enemy_infected_cero_sin_enemigos():
    w, me = make()
    assert P["enemy_infected"](me, w) == 0


def test_spore_apunta_a_la_casilla_con_esporas_mas_cercana():
    from world.entities import apply_spores
    w, me = make()
    apply_spores(w.grid.terrain_at(5, 3))       # esporas 2 al este
    assert P["spore_dist"](me, w) == 2
    assert P["spore_dx"](me, w) == 1
    assert P["spore_dy"](me, w) == 0


def test_spore_sin_esporas_devuelve_vacio():
    w, me = make()
    assert P["spore_dist"](me, w) == -1
    assert P["spore_dx"](me, w) == 0 and P["spore_dy"](me, w) == 0


def test_home_y_threat_distinguen_estructura_propia_de_enemiga():
    from world.entities import Refugio, Hive
    w, me = make()                               # me es facción "isengard"
    propia = Refugio(); propia.owner = "isengard"
    w.grid.cell_at(5, 3).occupant = propia       # 2 al este = home
    w.grid.cell_at(3, 1).occupant = Hive()       # owner cordyceps, 2 al norte = threat
    assert P["home_dist"](me, w) == 2
    assert P["home_dx"](me, w) == 1 and P["home_dy"](me, w) == 0
    assert P["threat_dist"](me, w) == 2
    assert P["threat_dx"](me, w) == 0 and P["threat_dy"](me, w) == -1


def test_home_y_threat_vacios_sin_estructuras():
    w, me = make()
    w.grid.cell_at(5, 3).occupant = Object("Rock", "#", 100)   # owner None: invisible
    assert P["home_dist"](me, w) == -1
    assert P["threat_dist"](me, w) == -1


def test_bitten_refleja_el_contador_de_mordida():
    w, me = make()
    assert P["bitten"](me, w) == 0
    me.bite_timer = 5
    assert P["bitten"](me, w) == 1


def test_roars_near_y_last_roar():
    w, me = make()                                # vision 3, centro (3,3)
    w.sounds_prev = [(4, 3, 8, "hom", "roar"), (6, 3, 8, "khazad", "roar")]  # dist 1 y 3, dentro de oído
    assert P["roars_near"](me, w) == 2
    assert P["last_roar"](me, w) == "khazad"      # el último de los oídos
    w.sounds_prev = []
    assert P["roars_near"](me, w) == 0 and P["last_roar"](me, w) == ""


def _hearer(x=0, y=0, hearing=8, vision=3):
    w = World(Grid(20, 1, grass))
    sp = compile_creature(
        f"creature A\nfaction f\nhealth 50\nvision {vision}\nhearing {hearing}\n"
        "lifespan 99\nstart:\n    wait(1)\n")
    me = Creature(sp, x, y)
    w.add_creature(me, x, y)
    return w, me


def test_louder_far_sound_beats_quiet_near():
    w, me = _hearer(0, 0, hearing=8)
    # cerca y flojo (dist 1, nivel 1) vs lejos y fuerte (dist 5, nivel 5)
    w.sounds_prev = [(1, 0, 2, "", "move"), (5, 0, 10, "", "shoot")]
    assert P["sound_dist"](me, w) == 5
    assert P["sound_dx"](me, w) == 1
    assert P["sound_level"](me, w) == 5


def test_sound_out_of_hearing_is_ignored():
    w, me = _hearer(0, 0, hearing=3)
    w.sounds_prev = [(10, 0, 100, "", "shoot")]       # dist 10 > hearing 3
    assert P["sound_dist"](me, w) == -1
    assert P["sound_level"](me, w) == 0


def test_zero_intensity_is_not_heard():
    w, me = _hearer(0, 0, hearing=8)
    w.sounds_prev = [(3, 0, 3, "", "move")]           # nivel = 3 - 3 = 0
    assert P["sound_dist"](me, w) == -1


def test_sound_perceptions_are_readonly():
    from catalog.names import PERCEPTIONS
    assert {"sound_dx", "sound_dy", "sound_dist", "sound_level"} <= PERCEPTIONS


def test_cover_oculta_del_scan_pero_no_de_los_totales():
    w, me = make()                      # observador en (3,3), vision 3
    w.grid.set_terrain(3, 4, Terrain("Cover", '"', 0, 0, conceals=True))
    enemy = Creature(spec(name="Ent", faction="fangorn"))
    w.add_creature(enemy, 3, 4)         # adyacente, pero en cover
    assert P["enemy_dist"](me, w) == -1         # el scan no lo ve
    assert P["enemies_near"](me, w) == 0
    assert P["total_enemies"](me, w) == 1       # el censo global sí lo cuenta
    assert w.grid.is_free(3, 4) is False        # sigue bloqueando el paso


def test_percepcion_infected_devuelve_el_flag():
    w, me = make()
    assert P["infected"](me, w) == 0        # humano por defecto
    me.infected = 1
    assert P["infected"](me, w) == 1


def test_la_tabla_cubre_todas_las_percepciones():
    from catalog.names import PERCEPTIONS
    assert set(P) == PERCEPTIONS
