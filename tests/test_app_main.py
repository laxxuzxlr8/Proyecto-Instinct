import pygame

from app.main import load_library, _window_spec
from app.layout import PANEL, VIEWPORT_W, VIEWPORT_H


def test_carga_sin_errores_el_mundo_tlou():
    library, errors = load_library()
    assert errors == []
    nombres = {s.name for s in library.species}
    assert {"Runner", "Clicker", "Soldier", "Scout"} <= nombres
    assert {"Raider", "Ranger", "Baiter", "Trapper", "Builder"} <= nombres
    assert len(library.species) == 12
    assert "," in library.terrain_by_char and "o" in library.object_by_char   # Asphalt y Car


def test_hay_mapa_de_cuarentena():
    library, _errors = load_library()
    assert any(m.name == "Cuarentena urbana" for m in library.maps)


def test_window_spec_ventana_usa_el_tamano_fijo_sin_flags():
    vw, vh, flags = _window_spec(False, (1920, 1080))
    assert (vw, vh) == (VIEWPORT_W, VIEWPORT_H)
    assert flags == 0


def test_window_spec_fullscreen_usa_el_escritorio_menos_el_panel():
    vw, vh, flags = _window_spec(True, (1920, 1080))
    assert vw == 1920 - PANEL
    assert vh == 1080
    assert flags & pygame.FULLSCREEN
