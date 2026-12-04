import pytest

from world.entities import Terrain, Object, Creature
from world.world import World
from loading.errors import LoadError
from loading.library import Library, load_directory
from runtime.simulation import Simulation


def test_add_terrain_y_first_terrain():
    lib = Library()
    g = Terrain("Grass", ".", 100, 2)
    r = Terrain("Road", ",", 50, 1)
    lib.add_terrain(g, "grass.te")
    lib.add_terrain(r, "road.te")
    assert lib.first_terrain is g
    assert lib.terrain_by_char["."] is g and lib.terrain_by_char[","] is r


def test_char_repetido_es_error():
    lib = Library()
    lib.add_terrain(Terrain("Grass", ".", 100, 2), "grass.te")
    with pytest.raises(LoadError):
        lib.add_object(Object("Dot", ".", 100), "dot.ob")      # char '.' ya usado


def test_cuarentena_es_40x40_con_emisores_que_proyectan_su_zona():
    library, errors = load_directory(".")
    assert errors == []
    cuarentena = next(m for m in library.maps if "Cuarentena" in m.name)
    grid = cuarentena.build_grid(library)
    assert (grid.width, grid.height) == (40, 40)

    # formato por capas: hay objetos sobre un terreno distinto del first_terrain
    primero = library.first_terrain.name
    assert any(grid.cell_at(x, y).occupant is not None and grid.terrain_at(x, y).name != primero
               for x, y in [(x, y) for y in range(grid.height) for x in range(grid.width)])

    from world.entities import Refugio, Hive
    celdas = [(x, y) for y in range(grid.height) for x in range(grid.width)]
    # El mapa NO pinta modificadores a mano: el refugio y el nido los emiten.
    assert not any(grid.terrain_at(x, y).spores is not None for x, y in celdas)
    assert not any(grid.terrain_at(x, y).shelter_projected for x, y in celdas)
    assert any(isinstance(grid.cell_at(x, y).occupant, Refugio) for x, y in celdas)
    assert any(isinstance(grid.cell_at(x, y).occupant, Hive) for x, y in celdas)

    # Tras un tick, el refugio proyecta Shelter y el nido siembra Spores (zonas acotadas).
    world = World(grid)
    world.end_of_tick()
    assert any(grid.terrain_at(x, y).is_sheltered for x, y in celdas)
    assert any(grid.terrain_at(x, y).spores is not None for x, y in celdas)


def _write(dirpath, nombre, contenido):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / nombre).write_text(contenido, encoding="utf-8")


def _tree(root):
    _write(root / "terrains", "grass.te", "terrain Grass\nchar .\nresource_max 100\nregen 2\n")
    _write(root / "objects", "rock.ob", "object Rock\nchar #\nresource_max 100\n")
    _write(root / "maps", "plain.map", "Plain\n...\n.#.\n...\n")
    _write(root / "creatures", "uruk.ins",
           "creature Uruk\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
           "start:\nmove(1, 0, 1)\ngoto start\n")


def test_load_directory_carga_todo(tmp_path):
    _tree(tmp_path)
    library, errors = load_directory(tmp_path)
    assert errors == []
    assert len(library.terrains) == 1 and len(library.objects) == 1
    assert len(library.maps) == 1 and len(library.species) == 1
    assert library.species[0].name == "Uruk"


def test_load_directory_reporta_lo_roto_y_sigue(tmp_path):
    _tree(tmp_path)
    _write(tmp_path / "terrains", "malo.te", "terrain Bad\nchar ..\nresource_max 100\nregen 2\n")
    _write(tmp_path / "creatures", "roto.ins", "creature\nfaction x\n")   # cabecera inválida
    library, errors = load_directory(tmp_path)
    assert len(errors) == 2                     # el .te malo y el .ins roto
    assert len(library.terrains) == 1           # el terreno bueno cargó igual
    assert len(library.species) == 1


def test_load_directory_registra_el_char_de_supplies():
    library, errors = load_directory(".")
    assert "$" in library.object_by_char
    assert library.object_by_char["$"].name == "Supplies"


def test_las_cinco_criaturas_4b_cargan():
    library, errors = load_directory(".")
    assert errors == []
    nombres = {sp.name for sp in library.species}
    for n in ["Raider", "Ranger", "Baiter", "Trapper", "Builder"]:
        assert n in nombres


def test_end_to_end_cargar_y_simular(tmp_path):
    _tree(tmp_path)
    library, errors = load_directory(tmp_path)
    world = World(library.maps[0].build_grid(library))
    c = Creature(library.species[0])
    world.add_creature(c, 0, 0)                 # (0,0) es '.', y (1,0) también
    Simulation(world).run_tick()
    assert (c.x, c.y) == (1, 0)                 # la criatura (move 1,0,1) avanzó


def test_el_refugio_es_un_almacen_de_mucha_reserva():
    library, errors = load_directory(".")
    assert errors == []
    refugio = library.object_by_char["R"]
    assert refugio.resource_max >= 300


def test_load_directory_sin_argumento_es_independiente_del_cwd(tmp_path, monkeypatch):
    # El profe clona y ejecuta desde cualquier carpeta: sin argumento, la carga
    # se ancla a la raíz del proyecto (via __file__), no al directorio de trabajo.
    monkeypatch.chdir(tmp_path)
    library, errors = load_directory()
    assert library.maps and library.species


def test_hay_supplies_cerca_del_refugio():
    lib, _ = load_directory()
    g = lib.maps[0].build_grid(lib)
    rx, ry = next((x, y) for y in range(g.height) for x in range(g.width)
                  if getattr(g.occupant_at(x, y), "char", None) == "R")
    cerca = [(x, y) for y in range(g.height) for x in range(g.width)
             if getattr(g.occupant_at(x, y), "name", None) == "Supplies"
             and max(abs(x - rx), abs(y - ry)) <= 6]
    assert len(cerca) >= 3                     # alijo de forraje al alcance del rincón firefly
