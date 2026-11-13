import pygame

from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature
from world.grid import Grid
from world.world import World
from app.layout import Layout
from app.renderer import Renderer
from app import theme

CREATURE_SRC = (
    "creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
    "start:\nwait(1)\ngoto start\n"
)


def grass():
    return Terrain("Grass", ".", 100, 2)


def _surface(layout):
    return pygame.Surface((layout.window_width, layout.window_height))


def _rgb(surface, punto):
    return tuple(surface.get_at(punto))[:3]


def test_dibuja_terreno_objeto_y_criatura():
    world = World(Grid(3, 1, grass))
    world.grid.cell_at(1, 0).occupant = Object("Rock", "#", 100)
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 2, 0)
    layout = Layout(3, 1, cell=32, panel=200)
    surface = _surface(layout)

    Renderer(layout, theme).draw(surface, world)

    assert _rgb(surface, (16, 16)) == theme.terrain_color("Grass")      # hierba
    assert _rgb(surface, (48, 16)) == theme.object_color("Rock")        # objeto
    assert _rgb(surface, (68, 16)) == theme.faction_color("isengard")   # círculo, a la izquierda de la inicial


def test_terreno_desconocido_usa_fallback():
    def lava():
        return Terrain("Lava", "~", 100, 2)
    world = World(Grid(1, 1, lava))
    layout = Layout(1, 1, cell=32, panel=200)
    surface = _surface(layout)

    Renderer(layout, theme).draw(surface, world)

    assert _rgb(surface, (16, 16)) == theme.FALLBACK


def _prep_library():
    from loading.library import Library
    from loading.maps import MapDef
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_object(Object("Rock", "#", 100), "rock.ob")
    lib.add_map(MapDef("Uno", ["..."] * 8))         # alto suficiente para los botones
    lib.add_species(compile_creature(CREATURE_SRC))
    lib.add_species(compile_creature(
        "creature Ent\nfaction fangorn\nhealth 150\nvision 4\nlifespan 900\n"
        "start:\nwait(1)\ngoto start\n"))
    return lib


def test_draw_preparation_resalta_la_especie_activa():
    from app.preparation import Preparation
    from app import renderer as rmod
    prep = Preparation(_prep_library())
    prep.select_species(1)
    layout = Layout(prep.world.grid.width, prep.world.grid.height, cell=32, panel=200)
    surface = _surface(layout)

    Renderer(layout, theme).draw_preparation(surface, prep)

    items = layout.panel_items(2, 1)              # 2 especies, 1 mapa
    sel = next(r for k, i, r in items if k == "species" and i == 1)
    nosel = next(r for k, i, r in items if k == "species" and i == 0)
    punto_sel = (sel[0] + 2, sel[1] + sel[3] // 2)        # a la izquierda, no bajo el texto
    punto_nosel = (nosel[0] + 2, nosel[1] + nosel[3] // 2)
    assert _rgb(surface, punto_sel) == rmod.SELECTED
    assert _rgb(surface, punto_nosel) == rmod.ROW_BG


def test_draw_log_muestra_las_ultimas_que_caben():
    layout = Layout(5, 5, cell=32, panel=200)
    surface = _surface(layout)
    rect = (0, 0, 100, 3 * 20)            # caben 3 líneas (alto 60, LOG_LINE_H 20)
    lineas = [f"l{i}" for i in range(10)]
    visibles = Renderer(layout, theme).draw_log(surface, lineas, rect)
    assert visibles == ["l7", "l8", "l9"]


def test_draw_running_resalta_la_velocidad_activa():
    from app.app import App
    from app import renderer as rmod
    app = App(_prep_library())
    app.preparation.place_at(0, 0)
    app.play()
    app.set_speed(10)
    layout = Layout(app.world.grid.width, app.world.grid.height, cell=32, panel=200)
    surface = _surface(layout)

    Renderer(layout, theme).draw_running(surface, app)

    botones = {b[0]: b[1] for b in layout.panel_buttons("running")}
    activo = botones["speed:10"]
    otro = botones["speed:30"]
    assert _rgb(surface, (activo[0] + 2, activo[1] + activo[3] // 2)) == rmod.SELECTED
    assert _rgb(surface, (otro[0] + 2, otro[1] + otro[3] // 2)) == rmod.ROW_BG
