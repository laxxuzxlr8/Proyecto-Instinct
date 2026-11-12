"""Fachada del front-end: texto .ins -> CreatureSpecies validada.

Encadena las tres etapas (tokenizar, parsear, validar). Si el archivo no
compila, propaga un CompileError (LexicalError / InstinctSyntaxError /
SemanticError) con su número de línea.
"""
from language.lexer import tokenize
from language.parser import parse
from language.checker import check


def compile_creature(text: str):
    tokens = tokenize(text)
    header, instructions = parse(tokens)
    return check(header, instructions)
