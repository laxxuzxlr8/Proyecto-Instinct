"""Arranque de la aplicación: ventana de preparación.

Carga el mundo, y deja al usuario elegir mapa y especie (en el panel) y colocar
o quitar criaturas con el ratón. El montaje vive en Preparation (sin pygame);
aquí solo traducimos eventos a sus métodos y dibujamos.
"""
import pygame

from loading.library import load_directory
from app.layout import Layout
from app.renderer import Renderer
from app.preparation import Preparation
from app import theme


def load_library():
    library, errors = load_directory(".")
    for error in errors:
        print(f"[carga] {error}")
    if not library.maps:
        raise SystemExit("no hay mapas cargados")
    if not library.species:
        raise SystemExit("no hay criaturas cargadas")
    return library


def _make_window(prep):
    layout = Layout(prep.world.grid.width, prep.world.grid.height)
    screen = pygame.display.set_mode((layout.window_width, layout.window_height))
    return layout, screen


def main():
    pygame.init()
    prep = Preparation(load_library())
    layout, screen = _make_window(prep)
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
            elif evento.type == pygame.MOUSEBUTTONDOWN:
                px, py = evento.pos
                cell = layout.cell_at_pixel(px, py)
                if cell is not None:
                    if evento.button == 1:
                        prep.place_at(*cell)
                    elif evento.button == 3:
                        prep.remove_at(*cell)
                else:
                    hit = layout.panel_item_at(px, py, len(prep.library.species), len(prep.library.maps))
                    if hit is not None:
                        kind, index = hit
                        if kind == "species":
                            prep.select_species(index)
                        else:
                            prep.select_map(index)
                            layout, screen = _make_window(prep)   # el mapa pudo cambiar de tamaño
                            renderer = Renderer(layout, theme)
        renderer.draw_preparation(screen, prep)
        pygame.display.flip()
        reloj.tick(30)
    pygame.quit()


if __name__ == "__main__":
    main()
