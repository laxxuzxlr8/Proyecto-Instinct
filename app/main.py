"""Arranque de la aplicación: ventana con preparación y simulación.

Carga el mundo y gestiona las dos fases con un App. En preparación el usuario
coloca criaturas y pulsa Play; en simulación controla el tiempo (pausa, paso,
velocidad) y puede reiniciar. Aquí solo traducimos eventos a métodos de App.
"""
import os
import sys

# Al lanzar este archivo como script (python app/main.py), Python pone app/ en
# sys.path —no la raíz—, y los imports absolutos (loading, world, ...) fallarían.
# Metemos la raíz del proyecto (la carpeta que contiene app/) al frente para que
# arranque desde un clon recién bajado sin configurar PYTHONPATH.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

from loading.library import load_directory
from app.layout import Layout
from app.renderer import Renderer
from app.app import App
from app import theme


def load_library():
    library, errors = load_directory()
    if not library.maps:
        raise SystemExit("no hay mapas cargados")
    if not library.species:
        raise SystemExit("no hay criaturas cargadas")
    return library, errors


def _display_flags(fullscreen):
    """Flags de set_mode: SCALED siempre (render interno escalado + remapeo del
    raton), mas FULLSCREEN cuando se pide pantalla completa."""
    return pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)


def _apply_display(layout, fullscreen):
    """Aplica el modo de pantalla y devuelve (screen, fullscreen_real). Si la
    pantalla completa escalada no se puede crear en este equipo, cae a ventana
    sin romper la app (fullscreen_real queda en False)."""
    size = (layout.window_width, layout.window_height)
    try:
        return pygame.display.set_mode(size, _display_flags(fullscreen)), fullscreen
    except pygame.error:
        return pygame.display.set_mode(size, _display_flags(False)), False


def _make_window(app, fullscreen=False):
    layout = Layout(app.world.grid.width, app.world.grid.height)
    screen, _fullscreen = _apply_display(layout, fullscreen)
    return layout, screen


def _click_preparacion(app, layout, px, py):
    cell = layout.unproject(px, py)
    if cell is not None:
        app.preparation.place_at(*cell)
        return
    from app.preparation import panel_entries
    item = layout.panel_hit(panel_entries(app.preparation.library), px, py)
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
    elif btn is None:
        cell = layout.unproject(px, py)        # clic en el viewport -> inspeccionar esa casilla
        if cell is not None:
            app.inspect_at(*cell)


PAN_KEY = {pygame.K_LEFT: (1, 0), pygame.K_RIGHT: (-1, 0),
           pygame.K_UP: (0, 1), pygame.K_DOWN: (0, -1),
           pygame.K_a: (1, 0), pygame.K_d: (-1, 0),
           pygame.K_w: (0, 1), pygame.K_s: (0, -1)}
PAN_STEP = 60
DRAG_THRESHOLD = 6        # px: por debajo, un clic derecho es "quitar", no "pan"


def main():
    pygame.init()
    library, errors = load_library()
    app = App(library, errors)
    layout, screen = _make_window(app)
    pygame.display.set_caption("Instinct — The Last of Us")
    renderer = Renderer(layout, theme)
    reloj = pygame.time.Clock()
    arrastrando = False
    arrastre_movido = 0
    fullscreen = False
    corriendo = True
    while corriendo:
        dt = reloj.tick(60)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    if fullscreen:                  # Esc sale de pantalla completa primero
                        screen, fullscreen = _apply_display(layout, False)
                    elif app.inspected_target() is not None:
                        app.clear_inspection()      # Esc retrocede un nivel: cierra el inspector...
                    # ...y sin selección no cierra la app (evita el cierre accidental; salir con la X)
                elif evento.key == pygame.K_F11:    # alterna ventana <-> pantalla completa
                    screen, fullscreen = _apply_display(layout, not fullscreen)
                elif evento.key == pygame.K_f:
                    app.toggle_follow()
                elif evento.key == pygame.K_n:
                    if app.phase == "running":      # solo hay sonidos en simulacion
                        app.toggle_noise_overlay()
                elif evento.key in PAN_KEY:
                    dx, dy = PAN_KEY[evento.key]
                    layout.camera.pan_by(dx * PAN_STEP, dy * PAN_STEP)
            elif evento.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                layout.camera.zoom_at(mx, my, evento.y)
                renderer.on_zoom_changed()
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 3:
                if layout.in_viewport(*evento.pos):   # el panel no arrastra el mapa
                    arrastrando = True
                    arrastre_movido = 0
            elif evento.type == pygame.MOUSEMOTION and arrastrando:
                layout.camera.pan_by(evento.rel[0], evento.rel[1])
                arrastre_movido += abs(evento.rel[0]) + abs(evento.rel[1])
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 3:
                arrastrando = False
                if arrastre_movido < DRAG_THRESHOLD and app.phase == "preparation":
                    cell = layout.unproject(*evento.pos)
                    if cell is not None:
                        app.preparation.remove_at(*cell)
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                px, py = evento.pos
                mapa_antes = app.preparation.map_index
                if app.phase == "preparation":
                    _click_preparacion(app, layout, px, py)
                else:
                    _click_simulacion(app, layout, px, py)
                if app.preparation.map_index != mapa_antes:   # nuevo mapa: reencuadrar
                    layout, screen = _make_window(app, fullscreen)
                    renderer = Renderer(layout, theme)
        app.update(dt)
        app.advance_anim(dt)
        if app.following:                      # la cámara sigue a la criatura seleccionada
            tgt = app.inspected_target()
            if tgt is not None and tgt[0] == "creature":
                pos = app.animator.pos_of(tgt[1])
                gx, gy = pos if pos is not None else (tgt[1].x, tgt[1].y)
                layout.center_on_cell(gx, gy)
        if app.phase == "preparation":
            renderer.draw_preparation(screen, app.preparation, app.log_lines())
        else:
            renderer.draw_running(screen, app)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
