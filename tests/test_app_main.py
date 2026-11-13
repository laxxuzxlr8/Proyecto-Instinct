from app.main import load_library


def test_load_library_devuelve_biblioteca_y_errores():
    library, errors = load_library()
    assert len(library.maps) >= 1 and len(library.species) >= 1
    assert isinstance(errors, list)
