from language.compiler import compile_creature
from world.entities import Terrain
from loading.library import Library
from loading.maps import MapDef
from app.app import App
from app.effects import EffectsAnimator


def _library():
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_map(MapDef("Uno", [".....", ".....", "....."]))
    lib.add_species(compile_creature(
        "creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
        "start:\nmove(1, 0, 1)\ngoto start\n"))
    return lib


def _con_una_criatura():
    app = App(_library())
    app.preparation.select_species(0)       # elige especie antes de colocar
    app.preparation.place_at(0, 1)          # un Uruk en (0,1)
    return app


def test_arranca_en_preparacion():
    app = App(_library())
    assert app.phase == "preparation" and app.simulation is None


def test_play_pasa_a_simulacion_y_recuerda_colocacion():
    app = _con_una_criatura()
    app.play()
    assert app.phase == "running"
    assert app.simulation is not None
    assert app._initial == [(app.preparation.library.species[0], 0, 1)]


def test_update_corre_ticks_segun_velocidad():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    app.update(1000)                        # 1 s a 10 tps -> 10 ticks
    assert app.world.tick == 10


def test_update_acumula_tiempo():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    app.update(50)                          # 50 ms < 100 ms/tick -> 0
    assert app.world.tick == 0
    app.update(50)                          # ahora 100 ms -> 1 tick
    assert app.world.tick == 1


def test_pausa_no_corre():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    app.toggle_pause()
    app.update(1000)
    assert app.world.tick == 0


def test_step_corre_un_solo_tick():
    app = _con_una_criatura(); app.play()
    app.step()
    assert app.world.tick == 1


def test_update_registra_transicion_de_movimiento():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    c = app.world.creatures[0]
    app.update(100)                      # 1 tick: el Uruk se mueve (1,0,1) de (0,1) a (1,1)
    assert app.animator.transitions[c] == (0, 1, 1, 1)


def test_advance_anim_completa_el_deslizamiento():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    c = app.world.creatures[0]
    app.update(100)
    assert app.animator.pos_of(c) == (0.0, 1.0)            # alpha 0: en origen
    app.advance_anim(app.animator.SLIDE_MS)
    assert app.animator.pos_of(c) == (1.0, 1.0)            # en destino


def test_en_pausa_el_deslizamiento_avanza_pero_no_entra_tick():
    app = _con_una_criatura(); app.play(); app.set_speed(10)
    c = app.world.creatures[0]
    app.update(100)                      # un tick -> transición
    tick_tras_mover = app.world.tick
    app.toggle_pause()
    app.update(1000)                     # pausado: no corre más ticks
    assert app.world.tick == tick_tras_mover
    app.advance_anim(app.animator.SLIDE_MS)   # pero el deslizamiento sí avanza
    assert app.animator.pos_of(c) == (1.0, 1.0)


def _app_con_criatura_fragil():
    from loading.library import Library
    from loading.maps import MapDef
    from world.entities import Terrain
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_map(MapDef("Uno", [".....", ".....", "....."]))
    lib.add_species(compile_creature(
        "creature Debil\nfaction isengard\nhealth 1\nvision 4\nlifespan 400\n"
        "start:\nwait(1)\ngoto start\n"))
    app = App(lib); app.preparation.select_species(0); app.preparation.place_at(2, 1)
    return app


def test_play_renueva_el_effects_animator():
    app = _con_una_criatura()
    e1 = app.effects
    app.play()
    assert app.effects is not e1 and isinstance(app.effects, EffectsAnimator)


def test_update_genera_efecto_de_muerte():
    app = _app_con_criatura_fragil(); app.play(); app.set_speed(10)
    app.update(100)                      # un tick: el desgaste la deja a 0 y muere
    assert app.world.creatures == []
    kinds = [k for (k, *_rest) in app.effects.overlays()]
    assert "death" in kinds


def test_advance_anim_envejece_los_efectos():
    app = _app_con_criatura_fragil(); app.play(); app.set_speed(10)
    app.update(100)                      # muerte -> overlay a progreso ~0
    p0 = app.effects.overlays()[0][3]
    app.advance_anim(100)
    assert app.effects.overlays()[0][3] > p0


def test_inspect_at_criatura_y_casilla():
    app = _con_una_criatura(); app.play()
    c = app.world.creatures[0]
    app.inspect_at(0, 1)                     # ahí está la criatura
    assert app.inspected_target() == ("creature", c)
    app.inspect_at(2, 2)                     # casilla vacía
    assert app.inspected_target() == ("tile", 2, 2)


def test_inspected_target_se_limpia_al_morir():
    app = _app_con_criatura_fragil(); app.play(); app.set_speed(10)
    c = app.world.creatures[0]
    app.inspect_at(2, 1)
    assert app.inspected_target() == ("creature", c)
    app.update(100)                          # muere por desgaste
    assert app.inspected_target() is None


def test_clear_y_restart_limpian_la_inspeccion():
    app = _con_una_criatura(); app.play()
    app.inspect_at(0, 1)
    app.clear_inspection()
    assert app.inspected_target() is None
    app.inspect_at(0, 1); app.restart()
    assert app.inspected is None


def test_toggle_follow():
    app = _con_una_criatura(); app.play()
    assert app.following is False
    app.toggle_follow(); assert app.following is True
    app.toggle_follow(); assert app.following is False


def test_log_lines_incluye_carga_says_y_muertes():
    app = App(_library(), load_errors=["mapa.map:3: char desconocido: 'x'"])
    app.preparation.select_species(0)
    app.preparation.place_at(0, 1)
    app.play()
    criatura = app.world.grid.occupant_at(0, 1)
    app.world.log_say(criatura, "hola")
    app.world.kill_creature(criatura)                         # muerte -> evento "death"
    lineas = app.log_lines()                                  # [(tipo, texto), ...]
    assert lineas[0] == ("loaderror", "mapa.map:3: char desconocido: 'x'")  # carga primero
    assert ("say", "t0 Uruk: hola") in lineas                 # con prefijo de tick
    assert ("death", "t0 Uruk murió") in lineas               # la muerte, coloreada


def test_log_lines_colapsa_eventos_consecutivos_identicos():
    app = App(_library())
    app.world.log_event("say", "Clicker", "clic")
    app.world.log_event("say", "Clicker", "clic")
    app.world.log_event("say", "Clicker", "clic")
    app.world.log_event("say", "Runner", "aaah")
    lineas = app.log_lines()
    assert lineas[0] == ("say", "t0 Clicker: clic ×3")        # tres seguidos -> ×3
    assert lineas[1] == ("say", "t0 Runner: aaah")            # distinto -> línea propia


def test_restart_vuelve_a_preparacion_con_colocacion_inicial():
    app = _con_una_criatura(); app.play()
    app.update(1000)                        # la criatura se mueve y el mundo cambia
    app.restart()
    assert app.phase == "preparation" and app.simulation is None
    assert app.world.tick == 0
    assert len(app.world.creatures) == 1
    criatura = app.world.grid.occupant_at(0, 1)
    assert criatura is not None and criatura.species.name == "Uruk"   # vuelta a su sitio


def test_el_visor_de_ruido_arranca_apagado_y_el_toggle_lo_invierte():
    app = App(_library())
    assert app.show_noise is False
    app.toggle_noise_overlay()
    assert app.show_noise is True
    app.toggle_noise_overlay()
    assert app.show_noise is False
