import pytest

from world.entities import Terrain, Object
from loading.errors import LoadError
from loading.elements import load_terrain, load_object

GRASS = "# grass.te\nterrain Grass\nchar .\nresource_max 100\nregen 2\n"
ROCK = "object Rock\nchar #\nresource_max 100\n"


def test_clone_terrain_es_independiente():
    t = Terrain("Grass", ".", 100, 2)
    c = t.clone()
    assert c is not t
    assert (c.name, c.char, c.resource_max, c.regen) == ("Grass", ".", 100, 2)
    assert c.reserve == 100
    c.damage(40)
    assert c.reserve == 60 and t.reserve == 100     # instancias independientes


def test_clone_object_es_independiente():
    o = Object("Rock", "#", 100)
    c = o.clone()
    assert c is not o and c.reserve == 100
    c.damage(10)
    assert o.reserve == 100


def test_load_terrain_valido():
    t = load_terrain(GRASS)
    assert isinstance(t, Terrain)
    assert (t.name, t.char, t.resource_max, t.regen) == ("Grass", ".", 100, 2)


def test_load_object_valido():
    o = load_object(ROCK)
    assert isinstance(o, Object)
    assert (o.name, o.char, o.resource_max) == ("Rock", "#", 100)


def test_comentario_de_linea_entera_se_ignora():
    t = load_terrain("# esto es hierba\nterrain Grass\nchar .\nresource_max 100\nregen 2\n")
    assert t.name == "Grass" and t.char == "."


def test_char_puede_ser_almohadilla():
    # '#' solo es comentario al principio de línea; como valor es un dato normal
    o = load_object("object Rock\nchar #\nresource_max 100\n")
    assert o.char == "#"


def test_primera_linea_mal():
    with pytest.raises(LoadError):
        load_terrain("hola\nchar .\n")


def test_falta_clave():
    with pytest.raises(LoadError):
        load_terrain("terrain Grass\nchar .\nregen 2\n")     # falta resource_max


def test_valor_no_entero():
    with pytest.raises(LoadError):
        load_terrain("terrain Grass\nchar .\nresource_max mucho\nregen 2\n")


def test_char_de_varios_caracteres():
    with pytest.raises(LoadError):
        load_terrain("terrain Grass\nchar ..\nresource_max 100\nregen 2\n")


def test_tipo_equivocado():
    with pytest.raises(LoadError):
        load_terrain(ROCK)      # es un object


def test_clave_desconocida():
    with pytest.raises(LoadError):
        load_object("object Rock\nchar #\nresource_max 100\ncolor rojo\n")


def test_load_terrain_con_move_noise_y_conceals():
    text = "terrain Cover\nchar \"\nresource_max 0\nregen 0\nmove_noise 0\nconceals 1\n"
    t = load_terrain(text)
    assert t.name == "Cover" and t.move_noise == 0 and t.conceals is True


def test_load_terrain_defaults_sin_claves_opcionales():
    t = load_terrain("terrain Grass\nchar .\nresource_max 100\nregen 2\n")
    assert t.move_noise == 1 and t.conceals is False


def test_load_terrain_move_noise_no_entero_es_error():
    with pytest.raises(LoadError):
        load_terrain("terrain X\nchar x\nresource_max 1\nregen 0\nmove_noise alto\n")


def test_load_terrain_infectable_opcional():
    base = load_terrain("terrain Asphalt\nchar ,\nresource_max 100\nregen 0\n")
    assert base.infectable is True
    shelter = load_terrain("terrain Shelter\nchar _\nresource_max 100\nregen 2\ninfectable 0\n")
    assert shelter.infectable is False


def test_load_terrain_walkable_opcional():
    pisable = load_terrain("terrain Grass\nchar .\nresource_max 100\nregen 2\n")
    assert pisable.walkable is True                 # default
    agua = load_terrain("terrain Water\nchar ~\nresource_max 100\nregen 2\nwalkable 0\n")
    assert agua.walkable is False


def test_load_terrain_walkable_no_entero_es_error():
    with pytest.raises(LoadError):
        load_terrain("terrain X\nchar x\nresource_max 1\nregen 0\nwalkable si\n")


def test_load_water_no_pisable_y_no_infectable():
    from pathlib import Path
    text = Path("terrains/water.te").read_text(encoding="utf-8")
    t = load_terrain(text, "water.te")
    assert t.name == "Water" and t.char == "~"
    assert t.walkable is False        # no se pisa
    assert t.infectable is False      # barrera: las esporas no prenden ni cruzan


def test_load_supplies_valido():
    o = load_object("object Supplies\nchar $\nresource_max 30\n")
    assert isinstance(o, Object)
    assert (o.name, o.char, o.resource_max) == ("Supplies", "$", 30)


def test_load_tree_y_deadtree_validos():
    arbol = load_object("object Tree\nchar T\nresource_max 40\n")
    assert isinstance(arbol, Object)
    assert (arbol.name, arbol.char, arbol.resource_max) == ("Tree", "T", 40)
    seco = load_object("object DeadTree\nchar t\nresource_max 25\n")
    assert (seco.name, seco.char, seco.resource_max) == ("DeadTree", "t", 25)


def test_load_refugio_es_instancia_de_refugio():
    from world.entities import Refugio
    o = load_object("object Refugio\nchar R\nresource_max 80\n")
    assert isinstance(o, Refugio)
    assert (o.name, o.char, o.resource_max) == ("Refugio", "R", 80)


def test_clone_de_refugio_conserva_el_tipo():
    from world.entities import Refugio
    o = load_object("object Refugio\nchar R\nresource_max 80\n")
    g = o.clone()
    assert isinstance(g, Refugio)
    assert (g.name, g.char, g.resource_max) == ("Refugio", "R", 80)


def test_load_hive_es_instancia_de_hive():
    from world.entities import Hive
    o = load_object("object Hive\nchar H\nresource_max 60\n")
    assert isinstance(o, Hive)
    assert (o.name, o.char, o.resource_max) == ("Hive", "H", 60)


def test_clone_de_hive_conserva_el_tipo():
    from world.entities import Hive
    o = load_object("object Hive\nchar H\nresource_max 60\n")
    g = o.clone()
    assert isinstance(g, Hive)
    assert (g.name, g.char, g.resource_max) == ("Hive", "H", 60)


def test_un_terreno_no_puede_declarar_el_char_reservado():
    with pytest.raises(LoadError):
        load_terrain("terrain Hueco\nchar -\nresource_max 100\nregen 2\n")


def test_un_objeto_no_puede_declarar_el_char_reservado():
    with pytest.raises(LoadError):
        load_object("object Hueco\nchar -\nresource_max 30\n")


def test_load_object_hive_con_spread_radius():
    from world.entities import Hive
    hive = load_object("object Hive\nchar H\nresource_max 60\nspread_radius 3\n", "hive.ob")
    assert isinstance(hive, Hive)
    assert hive.spread_radius == 3


def test_load_object_hive_sin_spread_radius_usa_default():
    from world.entities import Hive
    hive = load_object("object Hive\nchar H\nresource_max 60\n", "hive.ob")
    assert hive.spread_radius == 2


def test_load_object_refugio_con_shelter_radius():
    from world.entities import Refugio
    r = load_object("object Refugio\nchar R\nresource_max 300\nshelter_radius 3\n", "refugio.ob")
    assert isinstance(r, Refugio)
    assert r.shelter_radius == 3


def test_load_object_refugio_sin_shelter_radius_usa_default():
    from world.entities import Refugio
    r = load_object("object Refugio\nchar R\nresource_max 300\n", "refugio.ob")
    assert r.shelter_radius == 1


def test_load_object_clave_desconocida_en_objeto_generico():
    with pytest.raises(LoadError):
        load_object("object Rock\nchar #\nresource_max 100\nspread_radius 3\n", "rock.ob")
