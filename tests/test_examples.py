import os

import pytest

from language.compiler import compile_creature
from language.ast import CreatureSpecies

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
EJEMPLOS = ["uruk", "hobbit", "ent", "dwarf"]


def leer(nombre):
    with open(os.path.join(FIXTURES, nombre + ".ins"), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("nombre", EJEMPLOS)
def test_los_ejemplos_de_los_profes_compilan(nombre):
    sp = compile_creature(leer(nombre))
    assert isinstance(sp, CreatureSpecies)
    assert sp.name.lower() == nombre
    assert sp.health > 0 and sp.vision >= 1 and sp.lifespan > 0
    assert "start" in sp.program.labels


def test_uruk_tiene_las_etiquetas_esperadas():
    sp = compile_creature(leer("uruk"))
    for etiqueta in ["start", "wander", "bite", "hunt", "flee", "breed", "celebrate"]:
        assert etiqueta in sp.program.labels
