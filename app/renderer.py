"""Dibuja un World sobre una superficie: terrenos, objetos y criaturas.

No abre ninguna ventana; recibe la Surface donde pintar, así que se puede probar
en memoria. El color de cada criatura es el de su facción, con la inicial de la
especie encima.
"""
import pygame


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
        if self._font is None:
            if not pygame.font.get_init():
                pygame.font.init()
            self._font = pygame.font.SysFont(None, int(self.layout.cell * 0.8))
        texto = self._font.render(letra, True, self.theme.TEXT)
        surface.blit(texto, texto.get_rect(center=center))
