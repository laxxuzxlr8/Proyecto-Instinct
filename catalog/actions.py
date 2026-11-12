class Action:
    """Clase base de las acciones del lenguaje (move, attack, ...).

    Lleva los metadatos que identifican la acción: su nombre y cuántos
    argumentos recibe. Añadir una acción nueva al lenguaje es escribir una
    subclase más, sin tocar el parser ni el checker.
    """
    name: str = ""
    arity: int = 0


class Move(Action):
    name = "move"
    arity = 3


class Attack(Action):
    name = "attack"
    arity = 3


class Consume(Action):
    name = "consume"
    arity = 4


class Reproduce(Action):
    name = "reproduce"
    arity = 3


class Roar(Action):
    name = "roar"
    arity = 1


class Say(Action):
    name = "say"
    arity = 1


class Wait(Action):
    name = "wait"
    arity = 1


BASE_ACTIONS = [Move, Attack, Consume, Reproduce, Roar, Say, Wait]
