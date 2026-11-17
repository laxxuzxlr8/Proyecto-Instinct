from app.sprites import terrain_sprite_key, StubSpriteCache, TERRAIN_SPRITE, COVER_OVERLAY


def test_mapa_terreno_a_clave():
    assert terrain_sprite_key("Grass") == "grass_tile"
    assert terrain_sprite_key("Asphalt") == "asphalt_tile"
    assert terrain_sprite_key("Cover") == "cover_floor"
    assert terrain_sprite_key("Lava") is None        # desconocido


def test_overlay_del_cover_existe():
    assert COVER_OVERLAY == "cover_tall"
    assert "Cover" in TERRAIN_SPRITE


def test_stub_cache_siempre_devuelve_none():
    cache = StubSpriteCache()
    assert cache.get("grass_tile") is None
    assert cache.get("lo_que_sea") is None
