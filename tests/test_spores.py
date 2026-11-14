import pytest

from world.entities import Terrain, Spores, Creature, TERRAIN_BEHAVIORS
from world.grid import Grid
from world.world import World
from language.compiler import compile_creature
from loading.elements import load_terrain
from loading.errors import LoadError

SPORES_TE = "terrain Spores\nchar *\nresource_max 100\nregen 5\nbehavior spores\n"


def _mundo_de_esporas(w=3, h=3):
    """Mundo cuyo terreno es esporas frescas en todas las casillas."""
    return World(Grid(w, h, lambda: Spores("Spores", "*", 100, 5)))


def _especie(infected):
    flag = f"infected {infected}\n" if infected else ""
    return compile_creature(
        f"creature C\nfaction f\nhealth 40\nvision 3\nlifespan 400\n{flag}"
        "start:\n    wait(1)\n")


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


def test_esporas_danan_al_humano_encima():
    w = _mundo_de_esporas()
    humano = Creature(_especie(0))
    w.add_creature(humano, 1, 1)
    w.grid.terrain_at(1, 1).on_tick(w, 1, 1)
    assert humano.health == 40 - Spores.SPORE_DAMAGE


def test_esporas_curan_al_infectado_encima():
    w = _mundo_de_esporas()
    inf = Creature(_especie(1))
    w.add_creature(inf, 1, 1)
    w.grid.terrain_at(1, 1).on_tick(w, 1, 1)
    assert inf.health == 40 + Spores.SPORE_HEAL


def test_esporas_matan_al_humano_sin_vida():
    w = _mundo_de_esporas()
    humano = Creature(_especie(0))
    humano.health = Spores.SPORE_DAMAGE      # justo lo que quita
    w.add_creature(humano, 1, 1)
    w.grid.terrain_at(1, 1).on_tick(w, 1, 1)
    assert humano not in w.creatures
    assert w.grid.occupant_at(1, 1) is None


def test_esporas_revierten_al_under_cuando_se_agotan():
    bajo = Terrain("Asphalt", ",", 100, 0)
    s = Spores("Spores", "*", 100, 0, under=bajo)   # regen 0: no recrece
    s.reserve = 0
    w = _mundo_de_esporas()
    cambios = s.on_tick(w, 0, 0)
    assert cambios == [(0, 0, bajo)]


def test_on_placed_fija_under_a_la_base_del_mapa():
    s = Spores("Spores", "*", 100, 5)
    assert s.under is None
    base = Terrain("Asphalt", ",", 100, 0)
    s.on_placed(base)
    assert s.under is not None and s.under.name == "Asphalt"
    s.on_placed(Terrain("Grass", ".", 100, 2))      # ya fijado: no lo pisa
    assert s.under.name == "Asphalt"


def test_esporas_siembran_una_vecina_infectable():
    w = World(Grid(3, 3, lambda: Terrain("Asphalt", ",", 100, 0)), seed=1)
    s = Spores("Spores", "*", 100, 5)
    w.grid.set_terrain(1, 1, s)
    s.SPREAD_CHANCE = 1.0                              # fuerza la siembra
    cambios = s.on_tick(w, 1, 1)
    assert len(cambios) == 1
    (nx, ny, hija) = cambios[0]
    assert isinstance(hija, Spores)
    assert max(abs(nx - 1), abs(ny - 1)) == 1         # es vecina
    assert hija.under is not None and hija.under.name == "Asphalt"
    s.SPREAD_CHANCE = Spores.SPREAD_CHANCE             # restaura la constante de clase


def test_esporas_no_siembran_sobre_shelter_ni_sobre_esporas():
    w = World(Grid(3, 3, lambda: Terrain("Shelter", "_", 100, 2, infectable=False)), seed=1)
    s = Spores("Spores", "*", 100, 5)
    w.grid.set_terrain(1, 1, s)
    s.SPREAD_CHANCE = 1.0
    assert s.on_tick(w, 1, 1) is None                 # no hay candidata válida
    s.SPREAD_CHANCE = Spores.SPREAD_CHANCE


def test_expansion_es_determinista_por_semilla():
    def siembra():
        w = World(Grid(5, 5, lambda: Terrain("Asphalt", ",", 100, 0)), seed=7)
        s = Spores("Spores", "*", 100, 5)
        w.grid.set_terrain(2, 2, s)
        return s.on_tick(w, 2, 2)
    a, b = siembra(), siembra()
    assert [(x, y) for (x, y, _t) in (a or [])] == [(x, y) for (x, y, _t) in (b or [])]


def test_end_of_tick_aplica_esporas_a_quien_esta_encima():
    # humano pierde vida (1 por envejecer + SPORE_DAMAGE); infectado se cura neto
    w = _mundo_de_esporas(2, 1)
    humano = Creature(_especie(0)); w.add_creature(humano, 0, 0)
    inf = Creature(_especie(1)); w.add_creature(inf, 1, 0)
    w.end_of_tick()
    assert humano.health == 40 - 1 - Spores.SPORE_DAMAGE
    assert inf.health == 40 - 1 + Spores.SPORE_HEAL
