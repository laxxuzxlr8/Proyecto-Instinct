"""Dibuja un World sobre una superficie: terrenos, objetos y criaturas.

No abre ninguna ventana; recibe la Surface donde pintar, así que se puede probar
en memoria. El color de cada criatura es el de su facción, con la inicial de la
especie encima.
"""
import pygame

SELECTED = (70, 70, 90)        # fondo de la fila activa del panel
ROW_BG = (44, 44, 54)          # fondo de una fila normal


class Renderer:
    def __init__(self, layout, theme):
        self.layout = layout
        self.theme = theme
        self._font = None

    def draw(self, surface, world):
        surface.fill(self.theme.BACKGROUND)
        grid = world.grid
        for y in range(grid.height):
            for x in range(grid.width):
                self._draw_cell(surface, world, x, y)
        pygame.draw.rect(surface, self.theme.PANEL, self.layout.panel_rect())

    def _draw_cell(self, surface, world, x, y):
        rect = self.layout.cell_rect(x, y)
        terrain = world.grid.terrain_at(x, y)
        pygame.draw.rect(surface, self.theme.terrain_color(terrain.name), rect)
        occupant = world.grid.occupant_at(x, y)
        if occupant is not None:
            if occupant in world.creatures:
                self._draw_creature(surface, rect, occupant)
            else:
                pygame.draw.rect(surface, self.theme.object_color(occupant.name), rect)
        pygame.draw.rect(surface, self.theme.GRID_LINE, rect, width=1)

    def _draw_creature(self, surface, rect, creature):
        x, y, w, h = rect
        center = (x + w // 2, y + h // 2)
        pygame.draw.circle(surface, self.theme.faction_color(creature.faction), center, w // 2 - 2)
        self._draw_initial(surface, center, creature.species.name[0])

    def _draw_initial(self, surface, center, letra):
        texto = self._get_font().render(letra, True, self.theme.TEXT)
        surface.blit(texto, texto.get_rect(center=center))

    def _get_font(self):
        if self._font is None:
            if not pygame.font.get_init():
                pygame.font.init()
            self._font = pygame.font.SysFont(None, int(self.layout.cell * 0.8))
        return self._font

    def draw_preparation(self, surface, prep, log_lines=()):
        self.draw(surface, prep.world)
        items = self.layout.panel_items(len(prep.library.species), len(prep.library.maps))
        for kind, index, rect in items:
            if kind == "species":
                label = prep.library.species[index].name
                selected = index == prep.species_index
            else:
                label = prep.library.maps[index].name
                selected = index == prep.map_index
            self._draw_panel_row(surface, rect, label, selected)
        self.draw_buttons(surface, self.layout.panel_buttons("preparation"), active=None)
        self.draw_log(surface, log_lines, self.layout.log_rect(
            "preparation", len(prep.library.species), len(prep.library.maps)))

    def draw_running(self, surface, app):
        self.draw(surface, app.world)
        self.draw_buttons(surface, self.layout.panel_buttons("running"), active=f"speed:{app.speed}")
        self._draw_status(surface, app)
        self.draw_log(surface, app.log_lines(), self.layout.log_rect("running"))

    def draw_log(self, surface, lines, rect):
        from app.layout import LOG_LINE_H
        x, y, w, h = rect
        cupo = max(0, h // LOG_LINE_H)
        visibles = lines[-cupo:] if cupo else []
        for i, linea in enumerate(visibles):
            texto = self._get_font().render(linea, True, self.theme.TEXT)
            surface.blit(texto, (x, y + i * LOG_LINE_H))
        return visibles

    def draw_buttons(self, surface, buttons, active):
        for btn_id, rect, label in buttons:
            self._draw_panel_row(surface, rect, label, selected=btn_id == active)

    def _draw_status(self, surface, app):
        linea = f"tick {app.world.tick}  vivas {len(app.world.creatures)}"
        texto = self._get_font().render(linea, True, self.theme.TEXT)
        surface.blit(texto, (self.layout.grid_pixels_width + 10, 10))

    def _draw_panel_row(self, surface, rect, label, selected):
        pygame.draw.rect(surface, SELECTED if selected else ROW_BG, rect)
        texto = self._get_font().render(label, True, self.theme.TEXT)
        x, y, w, h = rect
        surface.blit(texto, texto.get_rect(midleft=(x + 6, y + h // 2)))
