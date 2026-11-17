"""Parser de descenso recursivo: tokens -> (cabecera, instrucciones).

El parser es puramente sintáctico: construye el AST y detecta líneas mal
formadas. Las validaciones de significado (claves de cabecera, etiquetas,
aridad) las hace el checker.
"""
from language.errors import InstinctSyntaxError
from language.lexer import tokenize
from language.tokens import TokenType
from language.ast import (
    Literal, Variable, UnaryOp, BinaryOp, FunctionCall,
    Label, Assignment, Goto, ConditionalGoto, ActionCall,
)

HEADER_KEYS = {"creature", "faction", "health", "vision", "lifespan", "hearing", "infected", "ammo"}
COMPARISON_OPS = {"<", "<=", ">", ">=", "==", "!="}


class Parser:
    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    # ---------------- utilidades de tokens ----------------
    def peek(self, offset: int = 0):
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]      # el token END
        return self.tokens[idx]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.type != TokenType.END:
            self.pos += 1
        return tok

    def check(self, type_, value=None) -> bool:
        tok = self.peek()
        if tok.type != type_:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def match(self, type_, value=None):
        if self.check(type_, value):
            return self.advance()
        return None

    def expect(self, type_, value=None, what=None):
        if self.check(type_, value):
            return self.advance()
        tok = self.peek()
        desc = what or (repr(value) if value is not None else type_.name)
        raise InstinctSyntaxError(tok.location, f"expected {desc}, got {tok.value!r}")

    def at_end(self) -> bool:
        return self.check(TokenType.END)

    def skip_newlines(self):
        while self.check(TokenType.NEWLINE):
            self.advance()

    def expect_end_of_line(self):
        if self.check(TokenType.NEWLINE):
            self.advance()
            return
        if self.at_end():
            return
        tok = self.peek()
        raise InstinctSyntaxError(tok.location, f"expected end of line, got {tok.value!r}")

    # ---------------- entrada principal ----------------
    def parse(self):
        header = self.parse_header()
        instructions = self.parse_body()
        return header, instructions

    def parse_header(self) -> dict:
        self.skip_newlines()
        if not self.check(TokenType.IDENTIFIER, "creature"):
            tok = self.peek()
            raise InstinctSyntaxError(tok.location, "file must start with 'creature <Name>'")
        header = {}
        while True:
            self.skip_newlines()
            if self.check(TokenType.IDENTIFIER, "start"):
                break
            if self.at_end():
                raise InstinctSyntaxError(self.peek().location, "missing 'start:' label")
            key_tok = self.expect(TokenType.IDENTIFIER, what="header key")
            key = key_tok.value
            if key not in HEADER_KEYS:
                raise InstinctSyntaxError(key_tok.location, f"unknown header key {key!r}")
            value_tok = self.advance()
            if key in ("creature", "faction"):
                if value_tok.type != TokenType.IDENTIFIER:
                    raise InstinctSyntaxError(value_tok.location, f"{key} expects a name")
            else:
                if value_tok.type != TokenType.NUMBER:
                    raise InstinctSyntaxError(value_tok.location, f"{key} expects a number")
            self.expect_end_of_line()
            if key in header:
                raise InstinctSyntaxError(key_tok.location, f"duplicate header key {key!r}")
            header[key] = value_tok
        return header

    def parse_body(self) -> list:
        self.expect(TokenType.IDENTIFIER, "start", what="'start'")
        self.expect(TokenType.SYMBOL, ":", what="':'")
        self.expect_end_of_line()
        instructions = []
        while not self.at_end():
            self.skip_newlines()
            if self.at_end():
                break
            instructions.append(self.parse_line())
            self.expect_end_of_line()
        return instructions

    # ---------------- una línea del cuerpo ----------------
    def parse_line(self):
        tok = self.peek()
        # etiqueta:  IDENT ':'
        if self.check(TokenType.IDENTIFIER) and self.peek(1).type == TokenType.SYMBOL and self.peek(1).value == ":":
            name = self.advance().value
            self.advance()  # ':'
            return Label(name, tok.location)
        # goto NAME
        if self.check(TokenType.KEYWORD, "goto"):
            self.advance()
            name_tok = self.expect(TokenType.IDENTIFIER, what="label name")
            return Goto(name_tok.value, tok.location)
        # if expr goto NAME
        if self.check(TokenType.KEYWORD, "if"):
            self.advance()
            condition = self.parse_expression()
            self.expect(TokenType.KEYWORD, "goto", what="'goto'")
            name_tok = self.expect(TokenType.IDENTIFIER, what="label name")
            return ConditionalGoto(condition, name_tok.value, tok.location)
        # IDENT ... -> asignación o acción
        if self.check(TokenType.IDENTIFIER):
            name_tok = self.advance()
            if self.check(TokenType.SYMBOL, "="):
                self.advance()
                value = self.parse_expression()
                return Assignment(name_tok.value, value, tok.location)
            if self.check(TokenType.SYMBOL, "("):
                args = self.parse_call_args()
                return ActionCall(name_tok.value, args, tok.location)
            raise InstinctSyntaxError(name_tok.location, f"expected '=' or '(' after {name_tok.value!r}")
        raise InstinctSyntaxError(tok.location, f"unexpected {tok.value!r} at start of line")

    def parse_call_args(self) -> list:
        self.expect(TokenType.SYMBOL, "(", what="'('")
        args = []
        if not self.check(TokenType.SYMBOL, ")"):
            args.append(self.parse_expression())
            while self.match(TokenType.SYMBOL, ","):
                args.append(self.parse_expression())
        self.expect(TokenType.SYMBOL, ")", what="')'")
        return args

    # ---------------- expresiones (por precedencia) ----------------
    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        node = self.parse_and()
        while self.check(TokenType.KEYWORD, "or"):
            op = self.advance()
            node = BinaryOp("or", node, self.parse_and(), op.location)
        return node

    def parse_and(self):
        node = self.parse_comparison()
        while self.check(TokenType.KEYWORD, "and"):
            op = self.advance()
            node = BinaryOp("and", node, self.parse_comparison(), op.location)
        return node

    def parse_comparison(self):
        node = self.parse_additive()
        while self.check(TokenType.SYMBOL) and self.peek().value in COMPARISON_OPS:
            op = self.advance()
            node = BinaryOp(op.value, node, self.parse_additive(), op.location)
        return node

    def parse_additive(self):
        node = self.parse_term()
        while self.check(TokenType.SYMBOL) and self.peek().value in ("+", "-"):
            op = self.advance()
            node = BinaryOp(op.value, node, self.parse_term(), op.location)
        return node

    def parse_term(self):
        node = self.parse_unary()
        while self.check(TokenType.SYMBOL) and self.peek().value in ("*", "/", "%"):
            op = self.advance()
            node = BinaryOp(op.value, node, self.parse_unary(), op.location)
        return node

    def parse_unary(self):
        tok = self.peek()
        if self.check(TokenType.KEYWORD, "not"):
            self.advance()
            return UnaryOp("not", self.parse_unary(), tok.location)
        if self.check(TokenType.SYMBOL, "-"):
            self.advance()
            return UnaryOp("-", self.parse_unary(), tok.location)
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()
        if self.check(TokenType.NUMBER):
            self.advance()
            return Literal(int(tok.value), tok.location)
        if self.check(TokenType.TEXT):
            self.advance()
            return Literal(tok.value, tok.location)
        if self.check(TokenType.SYMBOL, "("):
            self.advance()
            node = self.parse_expression()
            self.expect(TokenType.SYMBOL, ")", what="')'")
            return node
        if self.check(TokenType.IDENTIFIER):
            name_tok = self.advance()
            if self.check(TokenType.SYMBOL, "("):
                args = self.parse_call_args()
                return FunctionCall(name_tok.value, args, name_tok.location)
            return Variable(name_tok.value, name_tok.location)
        raise InstinctSyntaxError(tok.location, f"unexpected {tok.value!r} in expression")


def parse(tokens: list):
    return Parser(tokens).parse()


def parse_text(code: str):
    return parse(tokenize(code))
