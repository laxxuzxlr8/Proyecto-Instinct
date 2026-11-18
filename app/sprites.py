"""Carga, escala y cachea los sprites del terreno; mapea nombre de terreno -> clave.

Separado del renderer para no mezclar E/S de imágenes con el dibujo. Si un
sprite no existe en disco, get() devuelve None y el renderer cae al rombo de
color (degradación elegante): la app y los tests funcionan sin ningún PNG.

Cada sprite se escala para que su rombo mida TILE_W de ancho (así encaja en la
casilla) y lleva un ANCLA: el punto de la imagen (centro del rombo, o base en un
billboard) que debe caer sobre la casilla. La falda del suelo cuelga por debajo
del ancla y, al pintar de atrás hacia delante, la tapa la casilla de delante;
en el borde del mapa queda visible como borde 3D.
"""
import os
from collections import namedtuple

TERRAIN_DIR = os.path.join("app", "assets", "terrain")
CREATURE_DIR = os.path.join("app", "assets", "creatures")

TERRAIN_SPRITE = {"Grass": "grass_tile", "Asphalt": "asphalt_tile", "Cover": "cover_floor"}
COVER_OVERLAY = "cover_tall"
# Especie -> clave de sprite (billboard). Las 12 criaturas tienen arte propio; una
# especie sin entrada cae al círculo de facción (fallback).
CREATURE_SPRITE = {
    "Runner": "runner", "Clicker": "clicker", "Stalker": "stalker", "Bloater": "bloater",
    "Soldier": "soldier", "Scavenger": "scavenger", "Scout": "scout", "Builder": "builder",
    "Raider": "raider", "Ranger": "ranger", "Baiter": "baiter", "Trapper": "trapper",
}

# Ancla medida en los PNG reales: centro del rombo (ecuador) en los suelos 256x192,
# y base de la mata en cover_tall (256x384). ref_w = ancho del rombo en la imagen.
FLOOR_ANCHOR = (128, 87)
# Decals planos de 256x128 (rombo puro, sin falda): el ecuador cae a media altura.
DECAL_ANCHOR = (128, 64)
# Billboard de criatura: de pie, con los pies centrados en la base del lienzo.
# El tamaño en pantalla NO depende de la resolución del PNG, sino de estas dos
# proporciones; así se puede pedir el arte a más resolución (más nítido en zoom)
# sin recalibrar: se verá igual de grande.
CREATURE_SPAN = 1.6        # casillas de ancho que ocupa el billboard (tamaño en pantalla)
FEET_FRAC = 187 / 192      # altura (fracción del lienzo) a la que están los pies
_CRE = {"folder": CREATURE_DIR, "billboard_feet": True}
SPRITE_META = {
    "grass_tile":   {"ref_w": 256, "anchor": FLOOR_ANCHOR},
    "asphalt_tile": {"ref_w": 256, "anchor": FLOOR_ANCHOR},
    "cover_floor":  {"ref_w": 256, "anchor": FLOOR_ANCHOR},
    "cover_tall":   {"ref_w": 256, "anchor": (128, 318)},
    "shelter":      {"ref_w": 256, "anchor": DECAL_ANCHOR},
    "spores":       {"ref_w": 256, "anchor": DECAL_ANCHOR},
    "runner":       dict(_CRE),
    "clicker":      dict(_CRE),
    "stalker":      dict(_CRE),
    "bloater":      dict(_CRE),
    "soldier":      dict(_CRE),
    "scavenger":    dict(_CRE),
    "scout":        dict(_CRE),
    "builder":      dict(_CRE),
    "raider":       dict(_CRE),
    "ranger":       dict(_CRE),
    "baiter":       dict(_CRE),
    "trapper":      dict(_CRE),
}

Sprite = namedtuple("Sprite", "surface ax ay")   # surface escalada + ancla (en px escalados)


def terrain_sprite_key(name):
    return TERRAIN_SPRITE.get(name)


def creature_sprite_key(name):
    return CREATURE_SPRITE.get(name)


def scaled_anchor(ref_w, anchor, tile_w):
    """Factor de escala (TILE_W/ancho_rombo) y ancla escalada (ax, ay)."""
    scale = tile_w / ref_w
    ax, ay = anchor
    return (scale, round(ax * scale), round(ay * scale))


def creature_metrics(img_w, img_h, tile_w):
    """Escala y ancla (pies, centrados abajo) de un billboard de criatura, derivadas
    del TAMAÑO del PNG: el billboard ocupa CREATURE_SPAN casillas de ancho sea cual
    sea la resolución del arte, así que se ve igual de grande (más resolución = más
    nítido) sin recalibrar nada."""
    ref_w = img_w / CREATURE_SPAN
    return scaled_anchor(ref_w, (img_w / 2, img_h * FEET_FRAC), tile_w)


class SpriteCache:
    def __init__(self, folder=TERRAIN_DIR, tile_w=64):
        self.folder = folder
        self.tile_w = tile_w
        self._cache = {}

    def get(self, key):
        if not key or key not in SPRITE_META:   # terreno sin sprite -> fallback de color
            return None
        if key in self._cache:
            return self._cache[key]
        import pygame
        meta = SPRITE_META[key]
        folder = meta.get("folder", self.folder)   # cada sprite puede vivir en su carpeta
        path = os.path.join(folder, key + ".png")
        sprite = None
        if os.path.exists(path):
            raw = pygame.image.load(path).convert_alpha()
            if meta.get("billboard_feet"):   # criatura: tamaño derivado del PNG
                scale, ax, ay = creature_metrics(raw.get_width(), raw.get_height(), self.tile_w)
            else:
                scale, ax, ay = scaled_anchor(meta["ref_w"], meta["anchor"], self.tile_w)
            w = max(1, round(raw.get_width() * scale))
            h = max(1, round(raw.get_height() * scale))
            sprite = Sprite(pygame.transform.smoothscale(raw, (w, h)), ax, ay)
        self._cache[key] = sprite
        return sprite


class StubSpriteCache:
    """Cache que nunca tiene sprites: fuerza el fallback de color en los tests."""
    def get(self, key):
        return None
