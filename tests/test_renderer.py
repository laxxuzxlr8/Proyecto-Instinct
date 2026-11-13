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
