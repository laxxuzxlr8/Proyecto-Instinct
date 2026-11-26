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

# Carpeta de assets anclada a la ubicación de este módulo (app/sprites.py -> app/),
# no al directorio de trabajo: el arte se encuentra aunque la app se lance desde otra
# carpeta o desde un clon recién bajado.
_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
TERRAIN_DIR = os.path.join(_ASSETS, "terrain")
CREATURE_DIR = os.path.join(_ASSETS, "creatures")
OBJECT_DIR = os.path.join(_ASSETS, "objects")

TERRAIN_SPRITE = {"Grass": "grass_tile", "Asphalt": "asphalt_tile", "Cover": "cover_floor",
                  "Water": "water_tile"}
COVER_OVERLAY = "cover_tall"
SPRITE_FACES_RIGHT = True      # el arte de criatura mira a la derecha por defecto
# Especie -> clave de sprite (billboard). Las 12 criaturas tienen arte propio; una
# especie sin entrada cae al círculo de facción (fallback).
CREATURE_SPRITE = {
    "Runner": "runner", "Clicker": "clicker", "Stalker": "stalker", "Bloater": "bloater",
    "Soldier": "soldier", "Scavenger": "scavenger", "Scout": "scout", "Builder": "builder",
    "Raider": "raider", "Ranger": "ranger", "Baiter": "baiter", "Trapper": "trapper",
}
# Objeto -> clave de sprite (billboard). Una especie/objeto sin entrada cae al
# rombo de color (fallback).
OBJECT_SPRITE = {"Rock": "rock", "Car": "car", "Supplies": "supplies",
                 "Corpse": "corpse", "Barricade": "barricade", "Trap": "trap",
                 "Tree": "tree", "DeadTree": "deadtree", "Refugio": "refugio",
                 "Hive": "hive"}

# Ancla de un suelo = ecuador (centro) de su rombo principal, medido en el PNG real.
# Los tiles son 512x384 (rombo de 512 de ancho + falda colgando debajo); su rombo
# llena el ancho (ref_w=512) y se sitúa a distinta altura en cada arte, así que cada
# uno lleva su propia 'y' de ecuador (las matas que sobresalen no cuentan). ref_w = ancho del rombo.
# Decals planos de 256x128 (rombo puro, sin falda): el ecuador cae a media altura.
DECAL_ANCHOR = (128, 64)
# Billboard de criatura: de pie, con los pies centrados en la base del lienzo.
# El tamaño en pantalla NO depende de la resolución del PNG, sino de estas dos
# proporciones; así se puede pedir el arte a más resolución (más nítido en zoom)
# sin recalibrar: se verá igual de grande.
CREATURE_SPAN = 1.2        # casillas de ancho que ocupa un billboard de criatura por defecto
FEET_FRAC = 187 / 192      # altura (fracción del lienzo) a la que están los pies de la criatura


def _cre(span=CREATURE_SPAN):
    """Entrada de billboard de criatura. `span` (casillas de ancho) se puede dar
    por criatura para que una concreta se vea más pequeña sin tocar a las demás."""
    return {"folder": CREATURE_DIR, "kind": "creature", "span": span}


def _obj(span, drop=0.0):
    """Entrada de billboard de objeto, cada uno independiente:
    `span` = ancho VISIBLE del dibujo en casillas (medido sobre el contenido real
    del PNG, no el lienzo); `drop` = cuánto se hunde por debajo del centro del
    rombo (en casillas) para que el objeto se asiente dentro de la casilla en vez
    de flotar hacia arriba. Un objeto ancho y bajo necesita más `drop` que uno alto."""
    return {"folder": OBJECT_DIR, "kind": "object", "span": span, "drop": drop}


SPRITE_META = {
    "grass_tile":   {"ref_w": 512, "anchor": (256, 177)},
    "asphalt_tile": {"ref_w": 512, "anchor": (256, 201)},
    "cover_floor":  {"ref_w": 512, "anchor": (256, 178)},
    "water_tile":   {"ref_w": 512, "anchor": (256, 198)},
    "cover_tall":   {"ref_w": 350, "anchor": (128, 280)},   # ancla baja = hierba hundida en la casilla, no flotando
    "shelter":      {"ref_w": 256, "anchor": DECAL_ANCHOR},
    "spores":       {"ref_w": 256, "anchor": DECAL_ANCHOR},
    "runner":    _cre(), "clicker":   _cre(), "stalker": _cre(), "bloater": _cre(1.25),
    "soldier":   _cre(), "scavenger": _cre(), "scout":   _cre(), "builder": _cre(),
    "raider":    _cre(), "ranger":    _cre(), "baiter":  _cre(),
    "trapper":   _cre(0.90),            # arte más corpulento: se encoge solo él
    "car":       _obj(1.10, drop=0.25),
    "rock":      _obj(0.65, drop=0.16),
    "barricade": _obj(0.95, drop=0.05),  # muro
    "supplies":  _obj(0.70, drop=0.20),
    "corpse":    _obj(0.75, drop=0.20),  # tendido y plano: cruza la casilla y se asienta bajo
    "trap":      _obj(0.60, drop=0.11),  # pequeño y plano en el suelo
    "tree":      _obj(1.60, drop=0.08),  # árbol frondoso: copa ancha, buena presencia
    "deadtree":  _obj(1.15, drop=0.08),  # tronco seco y estrecho: alto y espigado
    "refugio":   _obj(1.75, drop=0.35),  # puesto firefly: ancho y bajo, asentado en la casilla
    "hive":      _obj(1.00, drop=0.22),  # nido de esporas cordyceps: plano, hundido en la casilla
}

Sprite = namedtuple("Sprite", "surface ax ay")   # surface escalada + ancla (en px escalados)


def terrain_sprite_key(name):
    return TERRAIN_SPRITE.get(name)


def creature_sprite_key(name):
    return CREATURE_SPRITE.get(name)


def object_sprite_key(name):
    return OBJECT_SPRITE.get(name)


def scaled_anchor(ref_w, anchor, tile_w):
    """Factor de escala (TILE_W/ancho_rombo) y ancla escalada (ax, ay)."""
    scale = tile_w / ref_w
    ax, ay = anchor
    return (scale, round(ax * scale), round(ay * scale))


def creature_metrics(img_w, img_h, tile_w, span=CREATURE_SPAN):
    """Escala y ancla (pies centrados abajo) de un billboard de criatura, derivadas
    del TAMAÑO del PNG: ocupa `span` casillas de ancho sea cual sea la resolución del
    arte, así que se ve igual de grande (más resolución = más nítido) sin recalibrar."""
    ref_w = img_w / span
    return scaled_anchor(ref_w, (img_w / 2, img_h * FEET_FRAC), tile_w)


def object_metrics(raw, tile_w, span, drop):
    """Escala y ancla de un billboard de objeto, medidas sobre el CONTENIDO real del
    PNG (su caja de píxeles no transparentes), no el lienzo: así `span` es el ancho
    visible del dibujo en casillas, predecible aunque el arte tenga márgenes distintos.
    El ancla es el centro-inferior del contenido, hundido `drop` casillas por debajo
    del centro del rombo para que el objeto se asiente en la casilla, no flote arriba."""
    r = raw.get_bounding_rect()
    scale = tile_w / (r.width / span)
    ax = (r.x + r.width / 2) * scale
    ay = (r.y + r.height) * scale - drop * tile_w
    return (scale, round(ax), round(ay))


class SpriteCache:
    def __init__(self, folder=TERRAIN_DIR, tile_w=64):
        self.folder = folder
        self.tile_w = tile_w
        self._cache = {}
        self._flipped = {}

    def get(self, key, flip=False):
        """El sprite de `key` (o None si no existe). Con flip=True devuelve su
        versión volteada horizontalmente (cacheada); el ancla no cambia porque los
        billboards de criatura están centrados."""
        sprite = self._load(key)
        if sprite is None or not flip:
            return sprite
        if key not in self._flipped:
            import pygame
            self._flipped[key] = sprite._replace(
                surface=pygame.transform.flip(sprite.surface, True, False))
        return self._flipped[key]

    def _load(self, key):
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
            kind = meta.get("kind")
            if kind == "object":             # tamaño/ancla sobre el contenido real + hundido
                scale, ax, ay = object_metrics(raw, self.tile_w, meta["span"], meta["drop"])
            elif kind == "creature":         # tamaño derivado del lienzo del PNG
                scale, ax, ay = creature_metrics(raw.get_width(), raw.get_height(),
                                                 self.tile_w, meta["span"])
            else:                            # suelo/decal: ancla fija en el rombo
                scale, ax, ay = scaled_anchor(meta["ref_w"], meta["anchor"], self.tile_w)
            w = max(1, round(raw.get_width() * scale))
            h = max(1, round(raw.get_height() * scale))
            sprite = Sprite(pygame.transform.smoothscale(raw, (w, h)), ax, ay)
        self._cache[key] = sprite
        return sprite


class StubSpriteCache:
    """Cache que nunca tiene sprites: fuerza el fallback de color en los tests."""
    def get(self, key, flip=False):
        return None
