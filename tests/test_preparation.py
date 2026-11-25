from language.compiler import compile_creature
from world.entities import Terrain, Object
from loading.library import Library
from loading.maps import MapDef
from app.preparation import Preparation, panel_entries


def _especie(nombre, faccion):
    return compile_creature(
        f"creature {nombre}\nfaction {faccion}\nhealth 50\nvision 4\nlifespan 400\n"
        "start:\nwait(1)\ngoto start\n")


def test_panel_entries_agrupa_por_faccion_y_ordena():
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_species(_especie("Zealot", "fireflies"))     # 0
    lib.add_species(_especie("Alpha", "cordyceps"))      # 1
    lib.add_species(_especie("Beta", "fireflies"))       # 2
    lib.add_species(_especie("Gamma", "cordyceps"))      # 3
    lib.add_map(MapDef("Uno", ["..", ".."]))             # 0
    lib.add_map(MapDef("Dos", ["..", ".."]))             # 1

    entries = panel_entries(lib)
    assert entries == [
        ("title", "CRIATURAS"),
        ("faction", "cordyceps"),
        ("species", 1, "Alpha"),
        ("species", 3, "Gamma"),
        ("faction", "fireflies"),
        ("species", 2, "Beta"),
        ("species", 0, "Zealot"),
        ("title", "MAPAS"),
        ("map", 1, "Dos"),
        ("map", 0, "Uno"),
    ]


def _library():
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    lib.add_object(Object("Rock", "#", 100), "rock.ob")
    lib.add_map(MapDef("Uno", ["...", ".#.", "..."]))
    lib.add_map(MapDef("Dos", ["....", "...."]))
    lib.add_species(compile_creature(
        "creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
        "start:\nwait(1)\ngoto start\n"))
    lib.add_species(compile_creature(
        "creature Ent\nfaction fangorn\nhealth 150\nvision 4\nlifespan 900\n"
        "start:\nwait(1)\ngoto start\n"))
    return lib


def test_mundo_inicial_vacio():
    prep = Preparation(_library())
    assert prep.world.creatures == []
    assert prep.world.grid.width == 3 and prep.world.grid.height == 3   # mapa 0 "Uno"


def test_sin_especie_seleccionada_no_coloca():
    prep = Preparation(_library())
    assert prep.species_index is None               # ninguna activa al iniciar
    assert prep.place_at(0, 0) is False             # no coloca sin elegir criatura
    assert prep.world.creatures == []


def test_place_at_en_hierba_libre():
    prep = Preparation(_library())
    prep.select_species(0)
    assert prep.place_at(0, 0) is True
    assert len(prep.world.creatures) == 1
    assert prep.world.grid.occupant_at(0, 0).species.name == "Uruk"     # especie 0


def test_place_at_sobre_roca_falla():
    prep = Preparation(_library())
    prep.select_species(0)
    assert prep.place_at(1, 1) is False                                 # (1,1) es '#'
    assert prep.world.creatures == []


def test_place_at_sobre_otra_criatura_falla():
    prep = Preparation(_library())
    prep.select_species(0)
    prep.place_at(0, 0)
    assert prep.place_at(0, 0) is False
    assert len(prep.world.creatures) == 1


def test_place_at_fuera_del_mapa_falla():
    prep = Preparation(_library())
    prep.select_species(0)
    assert prep.place_at(9, 9) is False


def test_remove_at_quita_criatura():
    prep = Preparation(_library())
    prep.select_species(0)
    prep.place_at(2, 0)
    assert prep.remove_at(2, 0) is True
    assert prep.world.creatures == []


def test_remove_at_en_vacio_o_sobre_objeto_no_hace_nada():
    prep = Preparation(_library())
    assert prep.remove_at(0, 0) is False            # terreno vacío
    assert prep.remove_at(1, 1) is False            # un objeto (roca), no se quita


def test_select_species_cambia_lo_que_coloca():
    prep = Preparation(_library())
    prep.select_species(1)
    prep.place_at(0, 0)
    assert prep.world.grid.occupant_at(0, 0).species.name == "Ent"


def test_select_map_reconstruye_mundo_vacio():
    prep = Preparation(_library())
    prep.select_species(0)
    prep.place_at(0, 0)
    prep.select_map(1)
    assert prep.world.creatures == []                                   # mundo fresco
    assert prep.world.grid.width == 4 and prep.world.grid.height == 2    # mapa 1 "Dos"
