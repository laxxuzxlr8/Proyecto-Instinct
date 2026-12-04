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


from app.sprites import StubSpriteCache


def _renderer(layout):
    return Renderer(layout, theme, sprites=StubSpriteCache())


def test_build_scene_ordena_suelo_rejilla_y_ocupantes():
    world = World(Grid(2, 2, grass))
    world.grid.cell_at(1, 0).occupant = Object("Rock", "#", 100)
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 1)
    layout = Layout(2, 2, panel=200)
    scene = _renderer(layout).build_scene(world)

    tipos = [cmd[0] for cmd in scene]
    assert tipos.count("floor") == 4
    primer_billboard = tipos.index("billboard")
    assert "grid" in tipos[:primer_billboard]
    assert all(t != "floor" for t in tipos[primer_billboard:])


def test_build_scene_fallback_de_color_sin_sprite():
    world = World(Grid(1, 1, grass))
    layout = Layout(1, 1, panel=200)
    scene = _renderer(layout).build_scene(world)
    floor = next(cmd for cmd in scene if cmd[0] == "floor")
    _tag, key, color, cx, cy = floor
    assert key is None                                   # stub: sin sprite
    assert color == theme.terrain_color("Grass")
    assert (cx, cy) == layout.project(0, 0)


def test_build_scene_ocupante_anclado_a_su_casilla():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 2, 1)
    layout = Layout(3, 3, panel=200)
    scene = _renderer(layout).build_scene(world)
    bb = next(cmd for cmd in scene if cmd[0] == "billboard")
    assert (bb[3], bb[4]) == layout.project(2, 1)


class _AnimFalso:
    """Animator de prueba: posición y facing fijos para una escena."""
    def __init__(self, pos=None, faces_left=False):
        self._pos = pos
        self._faces_left = faces_left
    def pos_of(self, creature):
        return self._pos
    def facing_of(self, creature):
        return self._faces_left


def test_build_scene_interpola_la_posicion_de_la_criatura():
    world = World(Grid(5, 5, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(5, 5, panel=200)
    anim = _AnimFalso(pos=(2.0, 0.0))                 # a medio camino hacia (4,0)
    bb = next(cmd for cmd in _renderer(layout).build_scene(world, anim) if cmd[0] == "billboard")
    assert (bb[3], bb[4]) == layout.project(2.0, 0.0)  # píxel interpolado
    assert (bb[3], bb[4]) != layout.project(0, 0)      # no el de su casilla entera


def test_build_scene_sin_animator_usa_la_casilla_entera():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 2, 1)
    layout = Layout(3, 3, panel=200)
    bb = next(cmd for cmd in _renderer(layout).build_scene(world) if cmd[0] == "billboard")
    assert (bb[3], bb[4]) == layout.project(2, 1)


def test_build_scene_marca_flip_segun_facing():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 1, 1)
    layout = Layout(3, 3, panel=200)
    anim = _AnimFalso(pos=None, faces_left=True)       # sin transición pero mira a la izquierda
    bb = next(cmd for cmd in _renderer(layout).build_scene(world, anim) if cmd[0] == "billboard")
    assert bb[6] is True                               # SPRITE_FACES_RIGHT=True + mira izq -> flip


def test_paint_con_animator_no_revienta():
    world = World(Grid(2, 2, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(2, 2, panel=200)
    surface = _surface(layout)
    anim = _AnimFalso(pos=(0.5, 0.5), faces_left=True)
    r = _renderer(layout)
    r.paint(surface, r.build_scene(world, anim))        # stub -> fallback de color + flip


class _FxFalso:
    """Effects de prueba: tinte fijo para toda criatura, una lista de overlays y,
    por defecto, sin lunge ni trazadoras (doble completo del EffectsAnimator)."""
    def __init__(self, tint=None, overlays=(), tracers=()):
        self._tint = tint
        self._overlays = list(overlays)
        self._tracers = list(tracers)
    def tint_of(self, creature):
        return self._tint
    def overlays(self):
        return self._overlays
    def tracers(self):
        return self._tracers
    def lunge_offset_of(self, creature):
        return (0.0, 0.0)


def test_build_scene_billboard_lleva_el_tinte():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 1, 1)
    layout = Layout(3, 3, panel=200)
    fx = _FxFalso(tint=(230, 60, 60, 160))
    bb = next(cmd for cmd in _renderer(layout).build_scene(world, None, fx) if cmd[0] == "billboard")
    assert bb[7] == (230, 60, 60, 160)


def test_build_scene_sin_effects_tinte_none():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 1, 1)
    layout = Layout(3, 3, panel=200)
    bb = next(cmd for cmd in _renderer(layout).build_scene(world) if cmd[0] == "billboard")
    assert bb[7] is None


def test_build_scene_anade_overlays_fx_al_final():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(3, 3, panel=200)
    fx = _FxFalso(overlays=[("death", 2, 2, 0.5)])
    scene = _renderer(layout).build_scene(world, None, fx)
    assert scene[-1][0] == "fx"                         # la pasada de overlays va al final
    _tag, kind, cx, cy, progreso = scene[-1]
    assert kind == "death" and (cx, cy) == layout.project(2, 2) and progreso == 0.5


def test_paint_con_tinte_y_overlays_no_revienta():
    world = World(Grid(2, 2, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(2, 2, panel=200)
    surface = _surface(layout)
    fx = _FxFalso(tint=(80, 210, 90, 120), overlays=[("poof", 1, 1, 0.3)])
    r = _renderer(layout)
    r.paint(surface, r.build_scene(world, None, fx))     # stub -> fallback de color + tinte + fx


def test_draw_running_con_inspeccion_no_revienta():
    from loading.library import Library
    from loading.maps import MapDef
    from app.app import App
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_map(MapDef("Uno", ["......"] * 8))
    lib.add_species(compile_creature(CREATURE_SRC))
    app = App(lib); app.preparation.select_species(0); app.preparation.place_at(1, 1); app.play()
    app.inspect_at(1, 1)                                 # criatura seleccionada
    layout = Layout(app.world.grid.width, app.world.grid.height, panel=260)
    r = Renderer(layout, theme, sprites=StubSpriteCache())
    surface = pygame.Surface((layout.window_width, layout.window_height))
    r.draw_running(surface, app)                         # inspector + resaltado + log recortado


def test_highlight_sigue_a_la_criatura_interpolada():
    world = World(Grid(5, 5, grass))
    c = Creature(compile_creature(CREATURE_SRC)); world.add_creature(c, 0, 0)
    layout = Layout(5, 5, panel=200)
    r = _renderer(layout)
    anim = _AnimFalso(pos=(2.0, 0.0))
    assert r._highlight_pos(("creature", c), anim) == (2.0, 0.0)        # posición interpolada
    assert r._highlight_pos(("tile", 3, 4), anim) == (3, 4)            # casilla fija


def test_build_scene_usa_el_sprite_de_la_criatura_cordyceps():
    from app.sprites import Sprite

    class FakeCache:
        def get(self, key):
            if key == "runner":
                return Sprite(pygame.Surface((10, 10), pygame.SRCALPHA), 5, 9)
            return None

    src = ("creature Runner\nfaction cordyceps\nhealth 50\nvision 5\nlifespan 300\n"
           "start:\nwait(1)\ngoto start\n")
    world = World(Grid(1, 1, grass))
    world.add_creature(Creature(compile_creature(src)), 0, 0)
    layout = Layout(1, 1, panel=200)
    r = Renderer(layout, theme, sprites=FakeCache())
    bb = next(cmd for cmd in r.build_scene(world) if cmd[0] == "billboard")
    assert bb[1] == "runner"                             # usa la clave del sprite, no None


def test_build_scene_usa_el_sprite_del_objeto():
    from app.sprites import Sprite

    class FakeCache:
        def get(self, key):
            if key == "car":
                return Sprite(pygame.Surface((10, 10), pygame.SRCALPHA), 5, 9)
            return None

    world = World(Grid(1, 1, grass))
    world.grid.cell_at(0, 0).occupant = Object("Car", "o", 60)
    layout = Layout(1, 1, panel=200)
    r = Renderer(layout, theme, sprites=FakeCache())
    bb = next(cmd for cmd in r.build_scene(world) if cmd[0] == "billboard")
    assert bb[1] == "car"                                # usa la clave del sprite, no None


def test_paint_no_revienta_en_memoria():
    world = World(Grid(2, 2, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(2, 2, panel=200)
    surface = _surface(layout)
    _renderer(layout).draw(surface, world)               # fallback de color, sin PNGs


def test_build_scene_decal_shelter_en_suelo_antes_de_ocupantes():
    world = World(Grid(2, 2, grass))
    world.grid.terrain_at(0, 0).shelter_projected = True
    layout = Layout(2, 2, panel=200)
    tipos = [cmd[0] for cmd in _renderer(layout).build_scene(world)]
    assert "shelter" in tipos
    primer_billboard = tipos.index("billboard") if "billboard" in tipos else len(tipos)
    assert tipos.index("shelter") < primer_billboard


def test_build_scene_decal_shelter_proyectado_por_el_refugio():
    from world.entities import Refugio
    world = World(Grid(3, 3, grass))
    world.grid.cell_at(1, 1).occupant = Refugio()
    world.project_object_fields()                 # el Refugio proyecta shelter en sus vecinas
    tipos = [cmd[0] for cmd in _renderer(Layout(3, 3, panel=200)).build_scene(world)]
    assert "shelter" in tipos                      # el refugio EMITIDO también se dibuja


def test_esporas_velan_al_ocupante_de_su_propia_casilla():
    from world.entities import apply_spores
    world = World(Grid(2, 2, grass))
    apply_spores(world.grid.terrain_at(1, 1))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 1, 1)   # mismo sitio
    layout = Layout(2, 2, panel=200)
    tipos = [cmd[0] for cmd in _renderer(layout).build_scene(world)]
    assert tipos.index("spores") > tipos.index("billboard")   # la nube se pinta sobre él


def test_esporas_no_tapan_a_la_criatura_de_delante():
    from world.entities import apply_spores
    world = World(Grid(3, 3, grass))
    apply_spores(world.grid.terrain_at(0, 0))                            # esporas atrás
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 2, 2)   # criatura delante
    layout = Layout(3, 3, panel=200)
    tipos = [cmd[0] for cmd in _renderer(layout).build_scene(world)]
    assert tipos.index("billboard") > tipos.index("spores")   # se pinta DESPUÉS (encima)


def test_redibujo_tras_zoom_no_revienta():
    world = World(Grid(3, 3, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 1, 1)
    layout = Layout(3, 3, panel=200)
    r = _renderer(layout)
    surface = _surface(layout)
    layout.camera.zoom_at(200, 200, +1)
    r.on_zoom_changed()                 # con stub no recrea; no debe romper
    r.draw(surface, world)


def test_paint_con_modificadores_no_revienta():
    from world.entities import apply_spores
    world = World(Grid(2, 2, grass))
    world.grid.terrain_at(0, 0).shelter_projected = True
    apply_spores(world.grid.terrain_at(1, 1))
    layout = Layout(2, 2, panel=200)
    surface = _surface(layout)
    _renderer(layout).draw(surface, world)               # fallback translúcido, sin PNGs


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
    from app.preparation import Preparation, panel_entries
    from app import renderer as rmod
    prep = Preparation(_prep_library())
    prep.select_species(1)                        # Ent
    layout = Layout(prep.world.grid.width, prep.world.grid.height, panel=200)
    surface = _surface(layout)

    _renderer(layout).draw_preparation(surface, prep)

    rows = layout.panel_rows(panel_entries(prep.library))
    sel = next(r for e, r in rows if e[0] == "species" and e[1] == 1)
    nosel = next(r for e, r in rows if e[0] == "species" and e[1] == 0)
    assert _rgb(surface, (sel[0] + 2, sel[1] + sel[3] // 2)) == rmod.SELECTED
    assert _rgb(surface, (nosel[0] + 2, nosel[1] + nosel[3] // 2)) == rmod.ROW_BG


def test_draw_log_muestra_las_ultimas_que_caben():
    layout = Layout(5, 5, panel=200)
    surface = _surface(layout)
    rect = (0, 0, 100, 3 * 20)            # caben 3 líneas (alto 60, LOG_LINE_H 20)
    lineas = [("say", f"l{i}") for i in range(10)]
    visibles = _renderer(layout).draw_log(surface, lineas, rect)
    assert visibles == [("say", "l7"), ("say", "l8"), ("say", "l9")]


def test_draw_running_resalta_la_velocidad_activa():
    from app.app import App
    from app import renderer as rmod
    app = App(_prep_library())
    app.preparation.select_species(0)
    app.preparation.place_at(0, 0)
    app.play()
    app.set_speed(2)
    layout = Layout(app.world.grid.width, app.world.grid.height, panel=200)
    surface = _surface(layout)

    _renderer(layout).draw_running(surface, app)

    botones = {b[0]: b[1] for b in layout.panel_buttons("running")}
    activo = botones["speed:2"]
    otro = botones["speed:1"]
    assert _rgb(surface, (activo[0] + 2, activo[1] + activo[3] // 2)) == rmod.SELECTED
    assert _rgb(surface, (otro[0] + 2, otro[1] + otro[3] // 2)) == rmod.ROW_BG


def test_render_objeto_con_shelter_y_objeto_con_esporas():
    from world.entities import apply_spores
    world = World(Grid(2, 1, grass))
    # casilla (0,0): objeto + shelter ; casilla (1,0): objeto + esporas
    world.grid.cell_at(0, 0).occupant = Object("Rock", "#", 100)
    world.grid.terrain_at(0, 0).shelter_projected = True
    world.grid.cell_at(1, 0).occupant = Object("Car", "o", 100)
    apply_spores(world.grid.terrain_at(1, 0))

    layout = Layout(2, 1, panel=200)
    renderer = _renderer(layout)
    scene = renderer.build_scene(world)
    tags = [cmd[0] for cmd in scene]
    assert "shelter" in tags          # decal de refugio en el suelo
    assert "spores" in tags           # nube de esporas en la capa alta
    assert tags.count("billboard") >= 2   # los dos objetos
    # y pinta sin reventar
    renderer.paint(_surface(layout), scene)


def test_build_scene_resaltado_va_antes_de_los_ocupantes():
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CREATURE_SRC)); world.add_creature(c, 1, 1)
    layout = Layout(3, 3, panel=200)
    scene = _renderer(layout).build_scene(world, highlight=(1, 1))
    tipos = [cmd[0] for cmd in scene]
    assert "highlight" in tipos
    assert tipos.index("highlight") < tipos.index("billboard")   # el rombo queda por debajo del sprite


def test_draw_inspector_no_usa_barras():
    assert not hasattr(Renderer, "_paint_stat_bar")       # barra eliminada: nada de codigo muerto
    layout = Layout(3, 3, panel=200)
    surface = _surface(layout)
    lines = [("header", "Grass", (200, 200, 200)), ("line", "Recurso: 100/100"), ("sep", "memoria")]
    _renderer(layout).draw_inspector(surface, lines, (layout.grid_pixels_width + 10, 40, 180, 200))


def _region_tiene_texto(surface, x, y, w, h, fondo):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if tuple(surface.get_at((xx, yy)))[:3] != fondo:
                return True
    return False


def test_draw_running_pinta_titulos_log_y_simulacion():
    from app.app import App
    app = App(_prep_library())
    app.preparation.select_species(0)
    app.preparation.place_at(0, 0)
    app.play()
    layout = Layout(app.world.grid.width, app.world.grid.height, panel=200)
    surface = _surface(layout)
    _renderer(layout).draw_running(surface, app)
    lx, ly, _w, _h = layout.log_rect("running", inspecting=False)
    assert _region_tiene_texto(surface, lx, ly - 20, 80, 18, theme.PANEL)        # titulo 'Log'
    sy = layout.buttons_block_top("running")
    assert _region_tiene_texto(surface, lx, sy, 100, 18, theme.PANEL)            # titulo 'Simulacion'


def _flip_objeto_en(scene, layout, x, y):
    """El flag de flip del billboard de objeto en la casilla (x, y) de una escena."""
    cx, cy = layout.project(x, y)
    bb = next(c for c in scene if c[0] == "billboard" and c[5] == "object"
              and (c[3], c[4]) == (cx, cy))
    return bb[6]


def test_muro_al_este_del_refugio_no_se_voltea():
    from world.entities import Refugio, Barricade
    world = World(Grid(5, 5, grass))
    world.grid.cell_at(2, 2).occupant = Refugio()
    world.grid.cell_at(4, 2).occupant = Barricade(50)      # al ESTE (|dx|=2 > |dy|=0)
    layout = Layout(5, 5, panel=200)
    scene = _renderer(layout).build_scene(world)
    assert _flip_objeto_en(scene, layout, 4, 2) is False   # lado E/O: sin voltear


def test_muro_al_norte_del_refugio_se_voltea():
    from world.entities import Refugio, Barricade
    world = World(Grid(5, 5, grass))
    world.grid.cell_at(2, 2).occupant = Refugio()
    world.grid.cell_at(2, 0).occupant = Barricade(50)      # al NORTE (|dy|=2 > |dx|=0)
    layout = Layout(5, 5, panel=200)
    scene = _renderer(layout).build_scene(world)
    assert _flip_objeto_en(scene, layout, 2, 0) is True    # lado N/S: volteado


def test_muro_sin_refugio_no_se_voltea():
    from world.entities import Barricade
    world = World(Grid(5, 5, grass))
    world.grid.cell_at(4, 2).occupant = Barricade(50)      # sin refugio en el mapa
    layout = Layout(5, 5, panel=200)
    scene = _renderer(layout).build_scene(world)
    assert _flip_objeto_en(scene, layout, 4, 2) is False


def test_build_scene_desplaza_al_atacante_por_el_lunge():
    from app.effects import EffectsAnimator
    world = World(Grid(3, 3, grass))
    c = Creature(compile_creature(CREATURE_SRC))
    world.add_creature(c, 1, 1)
    efectos = EffectsAnimator()
    efectos.lunges = [{"creature": c, "dx": 1, "dy": 0,
                       "age": EffectsAnimator.LUNGE_MS // 2, "dur": EffectsAnimator.LUNGE_MS}]
    layout = Layout(3, 3, panel=200)
    sin_offset = layout.project(1, 1)
    scene = _renderer(layout).build_scene(world, effects=efectos)
    bb = next(cmd for cmd in scene if cmd[0] == "billboard" and cmd[5] == "creature")
    assert (bb[3], bb[4]) != sin_offset      # se dibuja desplazado hacia el este


def test_build_scene_incluye_trazadora_y_paint_no_revienta():
    from app.effects import EffectsAnimator
    world = World(Grid(5, 1, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 2, 0)   # una entidad en escena
    efectos = EffectsAnimator()
    efectos.tracers_fx = [{"x": 0, "y": 0, "tx": 4, "ty": 0, "age": 0,
                           "dur": EffectsAnimator.TRACER_MS}]
    efectos.overlays_fx = [{"kind": "roar", "x": 2, "y": 0, "age": 0, "dur": 400},
                           {"kind": "destroy", "x": 3, "y": 0, "age": 0, "dur": 300}]
    layout = Layout(5, 1, panel=200)
    r = _renderer(layout)
    scene = r.build_scene(world, effects=efectos)
    tags = [cmd[0] for cmd in scene]
    assert "tracer" in tags
    assert tags.count("fx") == 2                 # roar + destroy
    # la trazadora va SOBRE el terreno pero DEBAJO de las entidades (como el resaltador)
    assert tags.index("tracer") < tags.index("billboard")
    r.paint(_surface(layout), scene)             # no debe romper


def test_el_color_de_la_trazadora_es_rojo():
    from app.renderer import TRACER_COLOR
    rojo, verde, azul = TRACER_COLOR
    assert rojo > 180 and verde < 120 and azul < 120   # rojo nítido, no amarillo


def test_build_scene_objeto_lleva_el_tinte_de_effects():
    world = World(Grid(3, 3, grass))
    world.grid.cell_at(1, 1).occupant = Object("Rock", "#", 100)
    layout = Layout(3, 3, panel=200)
    fx = _FxFalso(tint=(230, 60, 60, 160))
    bb = next(cmd for cmd in _renderer(layout).build_scene(world, None, fx)
              if cmd[0] == "billboard" and cmd[5] == "object")
    assert bb[7] == (230, 60, 60, 160)


def test_build_scene_sin_ruido_no_emite_tinte():
    world = World(Grid(2, 2, grass))
    layout = Layout(2, 2, panel=200)
    scene = _renderer(layout).build_scene(world)
    assert all(cmd[0] != "noise" for cmd in scene)


def test_build_scene_con_ruido_emite_un_tinte_por_casilla_bajo_los_ocupantes():
    world = World(Grid(2, 2, grass))
    world.add_creature(Creature(compile_creature(CREATURE_SRC)), 0, 0)
    layout = Layout(2, 2, panel=200)
    campo = {(0, 0): 5, (1, 0): 3}
    scene = _renderer(layout).build_scene(world, noise=campo)

    ruido = [cmd for cmd in scene if cmd[0] == "noise"]
    assert len(ruido) == 2
    # cada tinte es ("noise", (r,g,b,a), cx, cy) con color de 4 canales
    assert all(len(cmd[1]) == 4 for cmd in ruido)
    # el tinte va bajo los ocupantes: antes del primer billboard en la escena
    tipos = [cmd[0] for cmd in scene]
    assert max(i for i, t in enumerate(tipos) if t == "noise") < tipos.index("billboard")


def test_draw_running_con_el_visor_de_ruido_tine_la_casilla_ruidosa():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    try:
        from app.app import App
        from loading.library import Library
        from loading.maps import MapDef

        lib = Library()
        lib.add_terrain(grass(), "grass.te")
        lib.add_map(MapDef("Uno", [".....", ".....", "....."]))
        lib.add_species(compile_creature(CREATURE_SRC))
        app = App(lib)
        app.preparation.select_species(0)
        app.preparation.place_at(0, 1)
        app.play()
        app.world.sounds_prev = [(2, 1, 6, "", "roar")]   # fuente audible en (2, 1)

        layout = Layout(app.world.grid.width, app.world.grid.height, panel=200)
        renderer = _renderer(layout)
        punto = layout.project(2, 1)                      # pixel sobre la casilla ruidosa

        app.show_noise = False
        apagado = _surface(layout)
        renderer.draw_running(apagado, app)

        app.show_noise = True
        encendido = _surface(layout)
        renderer.draw_running(encendido, app)

        # con el visor ON el tinte de calor cambia el color de esa casilla
        assert _rgb(apagado, punto) != _rgb(encendido, punto)
    finally:
        pygame.display.quit()
