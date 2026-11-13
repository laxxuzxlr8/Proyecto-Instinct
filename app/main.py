"""Arranque de la aplicación: ventana con preparación y simulación.

Carga el mundo y gestiona las dos fases con un App. En preparación el usuario
coloca criaturas y pulsa Play; en simulación controla el tiempo (pausa, paso,
velocidad) y puede reiniciar. Aquí solo traducimos eventos a métodos de App.
"""
import pygame

from loading.library import load_directory
from app.layout import Layout
from app.renderer import Renderer
from app.app import App
from app import theme


def load_library():
    library, errors = load_directory(".")
    if not library.maps:
        raise SystemExit("no hay mapas cargados")
    if not library.species:
        raise SystemExit("no hay criaturas cargadas")
    return library, errors


def _make_window(app):
    layout = Layout(app.world.grid.width, app.world.grid.height)
    screen = pygame.display.set_mode((layout.window_width, layout.window_height))
    return layout, screen


def _click_preparacion(app, layout, px, py, button):
    cell = layout.cell_at_pixel(px, py)
    if cell is not None:
        if button == 1:
            app.preparation.place_at(*cell)
        elif button == 3:
            app.preparation.remove_at(*cell)
        return
    especies = len(app.preparation.library.species)
    mapas = len(app.preparation.library.maps)
    item = layout.panel_item_at(px, py, especies, mapas)
    if item is not None:
        kind, index = item
        if kind == "species":
            app.preparation.select_species(index)
        else:
            app.preparation.select_map(index)
        return
    if layout.panel_button_at(px, py, "preparation") == "play":
        app.play()


def _click_simulacion(app, layout, px, py):
    btn = layout.panel_button_at(px, py, "running")
    if btn == "pause":
        app.toggle_pause()
    elif btn == "step":
        app.step()
    elif btn == "restart":
        app.restart()
    elif btn is not None and btn.startswith("speed:"):
        app.set_speed(int(btn.split(":")[1]))


def main():
    pygame.init()
    library, errors = load_library()
    app = App(library, errors)
    layout, screen = _make_window(app)
    pygame.display.set_caption("Instinct — The Last of Us")
    renderer = Renderer(layout, theme)
    reloj = pygame.time.Clock()
    corriendo = True
    while corriendo:
        dt = reloj.tick(60)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                corriendo = False
            elif evento.type == pygame.MOUSEBUTTONDOWN:
                px, py = evento.pos
                mapa_antes = app.preparation.map_index
                if app.phase == "preparation":
                    _click_preparacion(app, layout, px, py, evento.button)
                else:
                    _click_simulacion(app, layout, px, py)
                if app.preparation.map_index != mapa_antes:   # el mapa cambió de tamaño
                    layout, screen = _make_window(app)
                    renderer = Renderer(layout, theme)
        app.update(dt)
        if app.phase == "preparation":
            renderer.draw_preparation(screen, app.preparation, app.log_lines())
        else:
            renderer.draw_running(screen, app)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
