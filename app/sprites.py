"""Carga y cachea los sprites del terreno; mapea nombre de terreno -> clave.

Separado del renderer para no mezclar E/S de imágenes con el dibujo. Si un
sprite no existe en disco, get() devuelve None y el renderer cae al rombo de
color (degradación elegante): la app y los tests funcionan sin ningún PNG.
"""
import os

TERRAIN_SPRITE = {"Grass": "grass_tile", "Asphalt": "asphalt_tile", "Cover": "cover_floor"}
COVER_OVERLAY = "cover_tall"


def terrain_sprite_key(name):
    return TERRAIN_SPRITE.get(name)


class SpriteCache:
    def __init__(self, folder=os.path.join("app", "assets", "terrain")):
        self.folder = folder
        self._cache = {}

    def get(self, key):
        if not key:                        # terreno sin sprite mapeado -> fallback de color
            return None
        if key in self._cache:
            return self._cache[key]
        import pygame
        path = os.path.join(self.folder, key + ".png")
        surface = pygame.image.load(path).convert_alpha() if os.path.exists(path) else None
        self._cache[key] = surface
        return surface


class StubSpriteCache:
    """Cache que nunca tiene sprites: fuerza el fallback de color en los tests."""
    def get(self, key):
        return None
