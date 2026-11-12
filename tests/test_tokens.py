from language.errors import Location
from language.tokens import Token, TokenType


def test_tokentype_tiene_newline_y_end():
    assert TokenType.NEWLINE
    assert TokenType.END


def test_token_guarda_tipo_valor_y_location():
    tok = Token(TokenType.NUMBER, "42", Location(1, 1))
    assert tok.type is TokenType.NUMBER
    assert tok.value == "42"
    assert tok.location == Location(1, 1)
