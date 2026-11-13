from app.main import load_library


def test_load_library_carga_mapas_y_especies():
    library = load_library()
    assert len(library.maps) >= 1
    assert len(library.species) >= 1
