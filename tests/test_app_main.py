from app.main import load_library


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
    assert any(m.name == "Zona de Cuarentena" for m in library.maps)
