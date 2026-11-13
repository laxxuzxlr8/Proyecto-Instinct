from catalog.names import CONSTANT_VALUES, CONSTANTS, READONLY_NAMES, PERCEPTIONS
from language.compiler import compile_creature
from world.entities import Creature

SPECIES_SRC = (
    "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\n"
    "start:\nwait(1)\ngoto start\n"
)


def test_constantes_tienen_su_valor():
    assert CONSTANT_VALUES == {"NONE": -1, "GROUND": 0, "OBJECT": 1, "ALLY": 2, "ENEMY": 3}


def test_constants_deriva_de_los_valores():
    assert CONSTANTS == set(CONSTANT_VALUES)
    assert READONLY_NAMES == PERCEPTIONS | CONSTANTS


def test_criatura_nace_con_memoria_vacia_y_sin_sueno():
    c = Creature(compile_creature(SPECIES_SRC))
    assert c.variables == {}
    assert c.asleep_turns == 0
