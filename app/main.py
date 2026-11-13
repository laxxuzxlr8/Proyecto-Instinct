"""Arranque de la aplicación: abre la ventana y dibuja el mundo.

Separa el montaje del mundo (build_demo_world, sin pygame) del bucle de ventana
(main). El bucle solo procesa el cierre y redibuja; aún no simula.
"""
import pygame

from loading.library import load_directory
from world.world import World
from world.entities import Creature
from app.layout import Layout
from app.renderer import Renderer
from app import theme


def especie(library, nombre):
    for species in library.species:
        if species.name == nombre:
            return species
    raise SystemExit(f"no se cargó la especie {nombre!r}")


def build_demo_world():
    library, errors = load_directory(".")
    for error in errors:
        print(f"[carga] {error}")
    if not library.maps:
        raise SystemExit("no hay mapas cargados")
    world = World(library.maps[0].build_grid(library), seed=7)
    world.add_creature(Creature(especie(library, "Uruk")), 5, 2)
    world.add_creature(Creature(especie(library, "Ent")), 8, 3)
    return world


def main():
    pygame.init()
    world = build_demo_world()
    layout = Layout(world.grid.width, world.grid.height)
    screen = pygame.display.set_mode((layout.window_width, layout.window_height))
    pygame.display.set_caption("Instinct")
    renderer = Renderer(layout, theme)
    reloj = pygame.time.Clock()
    corriendo = True
    while corriendo:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False
        renderer.draw(screen, world)
        pygame.display.flip()
        reloj.tick(30)
    pygame.quit()


if __name__ == "__main__":
    main()
