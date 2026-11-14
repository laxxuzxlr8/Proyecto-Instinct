import pytest

from world.entities import Terrain, Spores, TERRAIN_BEHAVIORS
from loading.elements import load_terrain
from loading.errors import LoadError

SPORES_TE = "terrain Spores\nchar *\nresource_max 100\nregen 5\nbehavior spores\n"


def test_spores_es_subclase_y_nunca_infectable():
    s = Spores("Spores", "*", 100, 5)
    assert isinstance(s, Terrain)
    assert s.infectable is False          # lo ya infectado no se re-infecta
    assert (s.SPORE_DAMAGE, s.SPORE_HEAL, s.SPREAD_CHANCE) == (3, 3, 0.15)


def test_spores_clone_preserva_subclase_y_under():
    bajo = Terrain("Asphalt", ",", 100, 0)
    s = Spores("Spores", "*", 100, 5, under=bajo)
    gemelo = s.clone()
    assert isinstance(gemelo, Spores)
    assert gemelo.under is not None and gemelo.under.name == "Asphalt"
    assert gemelo.infectable is False


def test_registro_behavior_mapea_a_spores():
    assert TERRAIN_BEHAVIORS["spores"] is Spores


def test_load_terrain_behavior_spores_instancia_subclase():
    t = load_terrain(SPORES_TE)
    assert isinstance(t, Spores)
    assert t.char == "*" and t.resource_max == 100 and t.regen == 5
    assert t.infectable is False


def test_load_terrain_behavior_desconocido_es_error():
    with pytest.raises(LoadError):
        load_terrain("terrain X\nchar q\nresource_max 1\nregen 0\nbehavior magia\n")
