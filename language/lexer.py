from language.errors import LexicalError, Location
from language.tokens import Token, TokenType

KEYWORDS = {"if", "goto", "and", "or", "not"}
# símbolos de un solo carácter (los de dos chars se arman en read_operator)
SINGLE_SYMBOLS = {"+", "-", "*", "/", "%", ",", ":", "(", ")"}
OPERATOR_STARTS = "<>=!"


class Lexer:
    def __init__(self, code: str):
        self.code = code
        self.position = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> list:
        tokens = []
        while not self.at_end():
            char = self.peek()
            location = Location(self.line, self.column)
            if char == "\n":
                self.advance()
                tokens.append(Token(TokenType.NEWLINE, "\n", location))
            elif char.isspace():            # espacios, tabs, \r de Windows
                self.advance()
            elif char == "#":
                while not self.at_end() and self.peek() != "\n":
                    self.advance()
            elif char.isalpha() or char == "_":
                word = self.read_while(lambda c: c.isalnum() or c == "_")
                kind = TokenType.KEYWORD if word in KEYWORDS else TokenType.IDENTIFIER
                tokens.append(Token(kind, word, location))
            elif char.isdigit():
                tokens.append(Token(TokenType.NUMBER, self.read_number(location), location))
            elif char == '"':
                tokens.append(Token(TokenType.TEXT, self.read_text(location), location))
            elif char in OPERATOR_STARTS:
                tokens.append(Token(TokenType.SYMBOL, self.read_operator(location), location))
            elif char in SINGLE_SYMBOLS:
                tokens.append(Token(TokenType.SYMBOL, self.advance(), location))
            else:
                raise LexicalError(location, f"unknown character {char!r}")
        tokens.append(Token(TokenType.END, "", Location(self.line, self.column)))
        return tokens

    def at_end(self) -> bool:
        return self.position >= len(self.code)

    def peek(self) -> str:
        return self.code[self.position]

    def advance(self) -> str:
        char = self.code[self.position]
        self.position += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def read_while(self, condition) -> str:
        start = self.position
        while not self.at_end() and condition(self.peek()):
            self.advance()
        return self.code[start:self.position]

    def read_number(self, location: Location) -> str:
        number = self.read_while(str.isdigit)
        # el lenguaje base solo tiene enteros: una letra, '_' o '.' tras el número es error
        if not self.at_end() and (self.peek().isalpha() or self.peek() in "_."):
            raise LexicalError(location, f"invalid number {number + self.peek()!r}")
        return number

    def read_text(self, location: Location) -> str:
        self.advance()  # consume la comilla de apertura
        text = self.read_while(lambda c: c not in '"\n')
        if self.at_end() or self.peek() != '"':
            raise LexicalError(location, "text without closing quotes")
        self.advance()  # consume la comilla de cierre
        return text

    def read_operator(self, location: Location) -> str:
        char = self.advance()
        has_eq = not self.at_end() and self.peek() == "="
        if char == "=":
            if has_eq:
                self.advance()
                return "=="
            return "="
        if char == "<":
            if has_eq:
                self.advance()
                return "<="
            return "<"
        if char == ">":
            if has_eq:
                self.advance()
                return ">="
            return ">"
        if char == "!":
            if has_eq:
                self.advance()
                return "!="
            raise LexicalError(location, "expected '!=' (Instinct uses 'not', not '!')")
        raise LexicalError(location, f"unknown operator {char!r}")


def tokenize(code: str) -> list:
    return Lexer(code).tokenize()
