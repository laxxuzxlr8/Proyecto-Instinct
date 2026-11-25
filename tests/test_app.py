from language.compiler import compile_creature
from world.entities import Terrain
from loading.library import Library
from loading.maps import MapDef
from app.app import App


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


def test_log_lines_incluye_carga_says_y_muertes():
    app = App(_library(), load_errors=["mapa.map:3: char desconocido: 'x'"])
    app.preparation.select_species(0)
    app.preparation.place_at(0, 1)
    app.play()
    criatura = app.world.grid.occupant_at(0, 1)
    app.world.log_say(criatura, "hola")
    app.world.log_error(criatura, "boom")
    lineas = app.log_lines()
    assert lineas[0] == "mapa.map:3: char desconocido: 'x'"   # error de carga primero
    assert "Uruk: hola" in lineas
    assert any(l.startswith("+ Uruk") for l in lineas)        # la muerte, con prefijo


def test_restart_vuelve_a_preparacion_con_colocacion_inicial():
    app = _con_una_criatura(); app.play()
    app.update(1000)                        # la criatura se mueve y el mundo cambia
    app.restart()
    assert app.phase == "preparation" and app.simulation is None
    assert app.world.tick == 0
    assert len(app.world.creatures) == 1
    criatura = app.world.grid.occupant_at(0, 1)
    assert criatura is not None and criatura.species.name == "Uruk"   # vuelta a su sitio
