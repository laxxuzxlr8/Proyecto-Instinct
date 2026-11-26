from app.sprites import terrain_sprite_key, SpriteCache, StubSpriteCache, TERRAIN_SPRITE, COVER_OVERLAY


def test_cache_real_tolera_clave_none_o_ausente():
    # terrenos sin sprite (Shelter, Spores) dan clave None -> no debe reventar
    c = SpriteCache(folder="carpeta_que_no_existe")
    assert c.get(None) is None
    assert c.get("grass_tile") is None     # fichero ausente -> None (fallback de color)


def test_mapa_terreno_a_clave():
    assert terrain_sprite_key("Grass") == "grass_tile"
    assert terrain_sprite_key("Asphalt") == "asphalt_tile"
    assert terrain_sprite_key("Cover") == "cover_floor"
    assert terrain_sprite_key("Lava") is None        # desconocido


def test_escala_y_ancla_a_tamano_de_casilla():
    from app.sprites import scaled_anchor
    # rombo fuente de 256 de ancho, centro en (128, 87); a TILE_W=256 no escala
    assert scaled_anchor(256, (128, 87), 256) == (1.0, 128, 87)
    # a la mitad (TILE_W=128): escala 0.5, ancla (64, 44 redondeado)
    scale, ax, ay = scaled_anchor(256, (128, 87), 128)
    assert scale == 0.5 and ax == 64 and ay == round(87 * 0.5)


def test_mapa_especie_a_sprite_de_criatura():
    from app.sprites import creature_sprite_key
    # cordyceps
    assert creature_sprite_key("Runner") == "runner"
    assert creature_sprite_key("Clicker") == "clicker"
    assert creature_sprite_key("Stalker") == "stalker"
    assert creature_sprite_key("Bloater") == "bloater"
    # fireflies
    assert creature_sprite_key("Soldier") == "soldier"
    assert creature_sprite_key("Scavenger") == "scavenger"
    assert creature_sprite_key("Scout") == "scout"
    assert creature_sprite_key("Builder") == "builder"
    # hunters
    assert creature_sprite_key("Raider") == "raider"
    assert creature_sprite_key("Ranger") == "ranger"
    assert creature_sprite_key("Baiter") == "baiter"
    assert creature_sprite_key("Trapper") == "trapper"
    assert creature_sprite_key("Lo-que-sea") is None    # especie desconocida: sin sprite


def test_sprite_de_criatura_se_busca_en_su_carpeta():
    from app.sprites import SPRITE_META, CREATURE_DIR
    assert SPRITE_META["runner"]["folder"] == CREATURE_DIR


def test_mapa_objeto_a_sprite():
    from app.sprites import object_sprite_key
    assert object_sprite_key("Car") == "car"
    assert object_sprite_key("Rock") == "rock"
    assert object_sprite_key("Supplies") == "supplies"
    assert object_sprite_key("Barricade") == "barricade"
    assert object_sprite_key("Corpse") == "corpse"
    assert object_sprite_key("Trap") == "trap"
    assert object_sprite_key("Desconocido") is None


def test_sprite_de_objeto_declara_carpeta_y_span():
    from app.sprites import SPRITE_META, OBJECT_DIR
    assert SPRITE_META["car"]["folder"] == OBJECT_DIR
    assert SPRITE_META["car"]["span"] > SPRITE_META["rock"]["span"]   # el coche es más grande


def test_mapa_arbol_a_sprite():
    from app.sprites import object_sprite_key
    assert object_sprite_key("Tree") == "tree"
    assert object_sprite_key("DeadTree") == "deadtree"


def test_sprite_de_arbol_declara_carpeta_y_posicion():
    from app.sprites import SPRITE_META, OBJECT_DIR
    for clave in ("tree", "deadtree"):
        assert SPRITE_META[clave]["folder"] == OBJECT_DIR
        assert SPRITE_META[clave]["kind"] == "object"
        assert "span" in SPRITE_META[clave] and "drop" in SPRITE_META[clave]
    # el árbol con hojas es un poco más ancho que el seco
    assert SPRITE_META["tree"]["span"] > SPRITE_META["deadtree"]["span"]


def test_billboard_de_criatura_se_ve_igual_a_cualquier_resolucion():
    # El tamaño en pantalla se deriva del PNG: un arte de 256 y otro de 512 (misma
    # proporción) se ven IGUAL de grandes; el de más resolución solo es más nítido.
    from app.sprites import creature_metrics, CREATURE_SPAN
    tw = 100
    s_lo, ax_lo, _ = creature_metrics(256, 192, tw)
    s_hi, ax_hi, _ = creature_metrics(512, 384, tw)
    assert round(256 * s_lo) == round(512 * s_hi) == round(tw * CREATURE_SPAN)  # mismo ancho
    assert ax_lo == round(256 * s_lo / 2) and ax_hi == round(512 * s_hi / 2)    # centrado


def test_overlay_del_cover_existe():
    assert COVER_OVERLAY == "cover_tall"
    assert "Cover" in TERRAIN_SPRITE


def test_stub_cache_siempre_devuelve_none():
    cache = StubSpriteCache()
    assert cache.get("grass_tile") is None
    assert cache.get("lo_que_sea") is None
    assert cache.get("runner", flip=True) is None       # acepta la firma con flip


def test_get_flip_devuelve_sprite_volteado_horizontalmente():
    import pygame
    from app.sprites import Sprite
    pygame.init()
    surf = pygame.Surface((4, 2), pygame.SRCALPHA)
    surf.set_at((0, 0), (255, 0, 0, 255))              # marca en el extremo izquierdo
    cache = SpriteCache()
    cache._cache["runner"] = Sprite(surf, 2, 1)        # inyecta un sprite ya "cargado"
    normal = cache.get("runner")
    flipped = cache.get("runner", flip=True)
    assert normal.surface.get_at((0, 0))[:3] == (255, 0, 0)
    assert flipped.surface.get_at((3, 0))[:3] == (255, 0, 0)   # la marca viajó al otro extremo
    assert (flipped.ax, flipped.ay) == (normal.ax, normal.ay)  # ancla centrada: no cambia


def test_get_flip_sin_sprite_sigue_siendo_none():
    cache = SpriteCache(folder="carpeta_que_no_existe")
    assert cache.get("grass_tile", flip=True) is None


def test_arte_de_criatura_mira_a_la_derecha_por_defecto():
    from app.sprites import SPRITE_FACES_RIGHT
    assert SPRITE_FACES_RIGHT is True


def test_mapa_refugio_a_sprite():
    from app.sprites import object_sprite_key, SPRITE_META, OBJECT_DIR
    assert object_sprite_key("Refugio") == "refugio"
    assert SPRITE_META["refugio"]["folder"] == OBJECT_DIR
    assert SPRITE_META["refugio"]["kind"] == "object"


def test_mapa_hive_a_sprite():
    from app.sprites import object_sprite_key, SPRITE_META, OBJECT_DIR
    assert object_sprite_key("Hive") == "hive"
    assert SPRITE_META["hive"]["folder"] == OBJECT_DIR
    assert SPRITE_META["hive"]["kind"] == "object"


def test_los_directorios_de_assets_son_absolutos_y_existen():
    # Anclados a la ubicación del módulo (via __file__): el arte carga aunque la
    # app se lance desde otra carpeta (un clon recién bajado por el profe).
    import os
    from app.sprites import TERRAIN_DIR, CREATURE_DIR, OBJECT_DIR
    for carpeta in (TERRAIN_DIR, CREATURE_DIR, OBJECT_DIR):
        assert os.path.isabs(carpeta)
        assert os.path.isdir(carpeta)
