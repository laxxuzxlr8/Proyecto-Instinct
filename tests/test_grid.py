import pytest

from language.compiler import compile_creature
from world.entities import Terrain, Object, Creature
from world.grid import Grid

SPECIES_SRC = (
    "creature Uruk\nfaction isengard\nhealth 80\nvision 6\nlifespan 400\n"
    "start:\nwait(1)\ngoto start\n"
)


def grass():
    return Terrain("Grass", ".", 100, 2)


def make_grid(w=3, h=3):
    return Grid(w, h, grass)


def test_cada_casilla_tiene_su_propio_terreno():
    g = make_grid()
    g.terrain_at(0, 0).damage(50)
    assert g.terrain_at(0, 0).reserve == 50
    assert g.terrain_at(1, 0).reserve == 100   # instancias distintas


def test_in_bounds():
    g = make_grid(3, 3)
    assert g.in_bounds(0, 0)
    assert g.in_bounds(2, 2)
    assert not g.in_bounds(3, 0)
    assert not g.in_bounds(-1, 0)


def test_place_y_occupant():
    g = make_grid()
    c = Creature(compile_creature(SPECIES_SRC))
    g.place(c, 1, 2)
    assert g.occupant_at(1, 2) is c
    assert c.x == 1 and c.y == 2


def test_place_sobre_ocupada_falla():
    g = make_grid()
    g.place(Object("Rock", "#", 100), 1, 1)
    with pytest.raises(ValueError):
        g.place(Object("Rock", "#", 100), 1, 1)


def test_place_fuera_del_mapa_falla():
    g = make_grid(2, 2)
    with pytest.raises(ValueError):
        g.place(Object("Rock", "#", 100), 5, 5)


def test_is_free():
    g = make_grid()
    assert g.is_free(0, 0)
    g.place(Object("Rock", "#", 100), 0, 0)
    assert not g.is_free(0, 0)
    assert not g.is_free(99, 99)


def water():
    return Terrain("Water", "~", 100, 2, walkable=False)


def test_is_free_falso_sobre_terreno_no_pisable():
    g = Grid(3, 3, water)
    assert g.is_free(0, 0) is False      # libre de ocupante pero no pisable


def test_place_sobre_terreno_no_pisable_falla():
    g = Grid(3, 3, water)
    with pytest.raises(ValueError):
        g.place(Creature(compile_creature(SPECIES_SRC)), 0, 0)


def test_remove_libera_la_casilla():
    g = make_grid()
    c = Creature(compile_creature(SPECIES_SRC))
    g.place(c, 0, 0)
    g.remove(0, 0)
    assert g.occupant_at(0, 0) is None
    assert c.x is None and c.y is None


def test_is_hidden():
    g = make_grid()
    # hierba con ocupante -> no oculto
    g.place(Creature(compile_creature(SPECIES_SRC)), 1, 1)
    assert g.is_hidden(1, 1) is False
    # cover con ocupante -> oculto
    g.set_terrain(0, 0, Terrain("Cover", '"', 0, 0, conceals=True))
    g.place(Creature(compile_creature(SPECIES_SRC)), 0, 0)
    assert g.is_hidden(0, 0) is True
    # cover vacía -> no oculto (no hay a quién ocultar)
    g.set_terrain(2, 2, Terrain("Cover", '"', 0, 0, conceals=True))
    assert g.is_hidden(2, 2) is False
