from catalog import registry
from catalog.names import PERCEPTIONS, CONSTANTS, READONLY_NAMES


def test_las_doce_acciones_base_con_su_aridad():
    esperado = {
        "move": 3, "attack": 3, "consume": 4, "reproduce": 3,
        "roar": 1, "say": 1, "wait": 1, "build": 3, "shoot": 3, "trap": 3, "stock": 3,
        "reload": 2,
    }
    reales = {name: a.arity for name, a in registry.ACTIONS.items()}
    assert reales == esperado


def test_las_dos_funciones_base():
    assert registry.FUNCTIONS["see"].arity == 2
    assert registry.FUNCTIONS["name"].arity == 2


def test_constantes_de_see():
    assert CONSTANTS == {"NONE", "GROUND", "OBJECT", "ALLY", "ENEMY"}


def test_percepciones_incluyen_las_clave():
    for p in ["health", "enemy_dist", "enemy_dx", "random", "tick", "last_roar", "ammo"]:
        assert p in PERCEPTIONS


def test_readonly_es_la_union_de_percepciones_y_constantes():
    assert READONLY_NAMES == PERCEPTIONS | CONSTANTS
