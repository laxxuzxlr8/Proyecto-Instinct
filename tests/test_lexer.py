import pytest

from language.errors import LexicalError
from language.lexer import tokenize
from language.tokens import TokenType


def values(code):
    return [t.value for t in tokenize(code)]


def test_identificadores_palabras_clave_y_numeros():
    toks = tokenize("if health 20")
    assert [t.type for t in toks] == [
        TokenType.KEYWORD, TokenType.IDENTIFIER, TokenType.NUMBER, TokenType.END,
    ]


def test_emite_newline_entre_lineas():
    toks = tokenize("goto a\ngoto b\n")
    nl = [t for t in toks if t.type == TokenType.NEWLINE]
    assert len(nl) == 2


def test_operadores_de_dos_caracteres_son_un_solo_token():
    assert values("a <= b")[:3] == ["a", "<=", "b"]
    assert values("a >= b")[:3] == ["a", ">=", "b"]
    assert values("a == b")[:3] == ["a", "==", "b"]
    assert values("a != b")[:3] == ["a", "!=", "b"]


def test_asignacion_usa_igual_simple():
    assert values("x = 1")[:3] == ["x", "=", "1"]


def test_bang_suelto_es_error():
    with pytest.raises(LexicalError):
        tokenize("x = !y")


def test_comentario_al_final_sin_newline_no_crashea():
    # regresión: antes lanzaba IndexError
    toks = tokenize("health 80\n# comentario sin salto final")
    assert toks[-1].type == TokenType.END


def test_comentario_se_ignora_pero_deja_newline():
    toks = tokenize("x = 1 # nota\ny = 2\n")
    assert values("x = 1 # nota\n")[:3] == ["x", "=", "1"]
    assert TokenType.NEWLINE in [t.type for t in toks]


def test_decimales_son_invalidos_en_la_base():
    with pytest.raises(LexicalError):
        tokenize("x = 3.14")


def test_crlf_de_windows_produce_un_solo_newline():
    toks = tokenize("goto a\r\ngoto b\r\n")
    nl = [t for t in toks if t.type == TokenType.NEWLINE]
    assert len(nl) == 2


def test_string_sin_cerrar_es_error():
    with pytest.raises(LexicalError):
        tokenize('say("hola)')


def test_rastrea_linea_y_columna():
    toks = tokenize("if\nhealth")
    assert toks[0].location.line == 1
    health = [t for t in toks if t.value == "health"][0]
    assert health.location.line == 2
