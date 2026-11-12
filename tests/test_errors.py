from language.errors import (
    Location, InstinctError, CompileError,
    LexicalError, InstinctSyntaxError, SemanticError, InstinctRuntimeError,
)


def test_location_str_muestra_linea_y_columna():
    assert str(Location(3, 7)) == "line 3, col 7"


def test_compile_error_guarda_location_y_message():
    err = CompileError(Location(5, 1), "algo mal")
    assert err.location == Location(5, 1)
    assert err.message == "algo mal"
    assert "algo mal" in str(err)


def test_jerarquia_de_excepciones():
    assert issubclass(LexicalError, CompileError)
    assert issubclass(InstinctSyntaxError, CompileError)
    assert issubclass(SemanticError, CompileError)
    assert issubclass(CompileError, InstinctError)
    assert issubclass(InstinctRuntimeError, InstinctError)
    # un error de ejecución NO es de compilación
    assert not issubclass(InstinctRuntimeError, CompileError)


def test_puedo_capturar_las_tres_de_compilacion_con_una_clausula():
    for exc in (LexicalError, InstinctSyntaxError, SemanticError):
        try:
            raise exc(Location(1, 1), "x")
        except CompileError:
            pass
        else:
            assert False, "deberia haberse capturado como CompileError"
