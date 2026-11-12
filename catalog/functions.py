class Function:
    """Clase base de las funciones reservadas del lenguaje (see, name, ...).

    Como las acciones, lleva nombre y aridad. Se usan dentro de expresiones
    y devuelven un valor.
    """
    name: str = ""
    arity: int = 0


class See(Function):
    name = "see"
    arity = 2


class Name(Function):
    name = "name"
    arity = 2


BASE_FUNCTIONS = [See, Name]
