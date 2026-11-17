import pytest

from language.errors import SemanticError, CompileError
from language.parser import parse_text
from language.checker import check
from language.ast import CreatureSpecies
from language.compiler import compile_creature

HEAD = "creature X\nfaction f\nhealth 80\nvision 6\nlifespan 400\nstart:\n"


def compile_body(lines):
    header, instrs = parse_text(HEAD + lines)
    return check(header, instrs)


def test_compila_una_criatura_valida():
    sp = compile_body("flee:\nif health < 20 goto flee\ngoto flee\n")
    assert isinstance(sp, CreatureSpecies)
    assert sp.name == "X" and sp.health == 80
    assert sp.program.labels["flee"] == 0


def test_falta_clave_de_cabecera():
    header, instrs = parse_text("creature X\nhealth 80\nvision 6\nlifespan 400\nstart:\ngoto a\na:\n")
    with pytest.raises(SemanticError):   # falta faction
        check(header, instrs)


def test_valor_de_cabecera_invalido():
    header, instrs = parse_text("creature X\nfaction f\nhealth 0\nvision 6\nlifespan 400\nstart:\ngoto a\na:\n")
    with pytest.raises(SemanticError):   # health debe ser > 0
        check(header, instrs)


def test_goto_a_etiqueta_inexistente():
    with pytest.raises(SemanticError):
        compile_body("goto noexiste\n")


def test_goto_start_es_valido():
    # 'start:' es la etiqueta implícita del inicio del cuerpo: se puede saltar a ella
    sp = compile_body("goto start\n")
    assert sp.program.labels["start"] == 0


def test_etiqueta_duplicada():
    with pytest.raises(SemanticError):
        compile_body("a:\ngoto a\na:\n")


def test_accion_desconocida():
    with pytest.raises(SemanticError):
        compile_body("fly(1, 2)\n")


def test_aridad_incorrecta():
    with pytest.raises(SemanticError):
        compile_body("move(1, 2)\n")   # move espera 3


def test_funcion_desconocida_en_expresion():
    with pytest.raises(SemanticError):
        compile_body("if nope(1) > 0 goto a\na:\n")


def test_asignar_a_percepcion_es_error():
    with pytest.raises(SemanticError):
        compile_body("health = 5\n")


def test_asignar_a_constante_es_error():
    with pytest.raises(SemanticError):
        compile_body("GROUND = 5\n")


def test_hearing_defaults_to_vision():
    sp = compile_body("    wait(1)\n")
    assert sp.hearing == 6          # = vision de HEAD


def test_hearing_explicit():
    code = ("creature X\nfaction f\nhealth 80\nvision 6\nhearing 9\n"
            "lifespan 400\nstart:\n    wait(1)\n")
    header, instrs = parse_text(code)
    assert check(header, instrs).hearing == 9


def test_hearing_must_be_positive():
    code = ("creature X\nfaction f\nhealth 80\nvision 6\nhearing 0\n"
            "lifespan 400\nstart:\n    wait(1)\n")
    header, instrs = parse_text(code)
    with pytest.raises(SemanticError):
        check(header, instrs)


def test_infected_ausente_por_defecto_humano():
    sp = compile_creature(
        "creature Soldier\nfaction fireflies\nhealth 50\nvision 5\nlifespan 100\n"
        "start:\n    wait(1)\n")
    assert sp.infected == 0


def test_infected_uno_es_valido():
    sp = compile_creature(
        "creature Runner\nfaction cordyceps\nhealth 40\nvision 7\nlifespan 200\n"
        "infected 1\nstart:\n    wait(1)\n")
    assert sp.infected == 1


def test_infected_valor_invalido_es_error():
    with pytest.raises(SemanticError):
        compile_creature(
            "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\n"
            "infected 2\nstart:\n    wait(1)\n")


def test_no_se_puede_asignar_a_infected():
    with pytest.raises(SemanticError):
        compile_creature(
            "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\n"
            "start:\n    infected = 1\n")


def test_ammo_ausente_default_cero():
    sp = compile_creature(
        "creature Marksman\nfaction hunters\nhealth 80\nvision 4\nlifespan 400\n"
        "start:\n    wait(1)\n")
    assert sp.ammo == 0


def test_ammo_explicito_queda_en_la_especie():
    sp = compile_creature(
        "creature Marksman\nfaction hunters\nhealth 80\nvision 4\nlifespan 400\n"
        "ammo 5\nstart:\n    wait(1)\n")
    assert sp.ammo == 5


def test_ammo_cero_es_valido():
    sp = compile_creature(
        "creature Marksman\nfaction hunters\nhealth 80\nvision 4\nlifespan 400\n"
        "ammo 0\nstart:\n    wait(1)\n")
    assert sp.ammo == 0


def test_ammo_negativo_no_compila():
    # el signo menos no es parte de un literal numerico de cabecera: lo rechaza
    # el parser antes de llegar al checker (ambos errores son CompileError)
    with pytest.raises(CompileError):
        compile_creature(
            "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\n"
            "ammo -1\nstart:\n    wait(1)\n")


def test_no_se_puede_asignar_a_ammo():
    with pytest.raises(SemanticError):
        compile_creature(
            "creature X\nfaction f\nhealth 1\nvision 1\nlifespan 1\n"
            "start:\n    ammo = 3\n")


def test_build_compila_con_tres_argumentos():
    sp = compile_body("build(1, 0, 20)\ngoto start\n")
    assert isinstance(sp, CreatureSpecies)


def test_build_con_aridad_incorrecta_es_error():
    with pytest.raises(SemanticError):
        compile_body("build(1, 0)\ngoto start\n")   # build espera 3 argumentos
