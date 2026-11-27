import pygame

from app.main import load_library, _display_flags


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


def test_display_flags_ventana_tiene_scaled_y_no_fullscreen():
    flags = _display_flags(False)
    assert flags & pygame.SCALED
    assert not (flags & pygame.FULLSCREEN)


def test_display_flags_fullscreen_tiene_scaled_y_fullscreen():
    flags = _display_flags(True)
    assert flags & pygame.SCALED
    assert flags & pygame.FULLSCREEN
