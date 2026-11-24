"""Funciones reservadas del lenguaje (see, name). Como las acciones, cada una
es una subclase que sabe calcularse sola (polimorfismo). Reciben la criatura
que pregunta y el mundo, y usan coordenadas ABSOLUTAS del canvas.
"""
from catalog.names import CONSTANT_VALUES


class Function:
    """Clase base de las funciones reservadas: nombre, aridad y cómo se evalúa."""
    name: str = ""
    arity: int = 0

    def evaluate(self, creature, world, args, location):
        raise NotImplementedError


def _distance(creature, x, y):
    return max(abs(x - creature.x), abs(y - creature.y))


class See(Function):
    name = "see"
    arity = 2

    def evaluate(self, creature, world, args, location):
        x, y = args
        if _distance(creature, x, y) > creature.vision:
            return CONSTANT_VALUES["NONE"]
        if x == creature.x and y == creature.y:
            return CONSTANT_VALUES["ALLY"]
        if not world.grid.in_bounds(x, y):
            return CONSTANT_VALUES["OBJECT"]        # el borde es un muro
        occupant = world.grid.occupant_at(x, y)
        if occupant is None or world.grid.is_hidden(x, y):   # Cover: la casilla parece vacía
            return CONSTANT_VALUES["GROUND"]
        if occupant in world.creatures:
            same = occupant.faction == creature.faction
            return CONSTANT_VALUES["ALLY"] if same else CONSTANT_VALUES["ENEMY"]
        return CONSTANT_VALUES["OBJECT"]


class Name(Function):
    name = "name"
    arity = 2

    def evaluate(self, creature, world, args, location):
        x, y = args
        if _distance(creature, x, y) > creature.vision or not world.grid.in_bounds(x, y):
            return ""
        occupant = world.grid.occupant_at(x, y)
        if occupant is not None and not world.grid.is_hidden(x, y):
            return occupant.name
        return world.grid.terrain_at(x, y).name


class Free(Function):
    """Dice si la casilla (x, y) es PISABLE ahora mismo: devuelve 1 si la
    criatura podría dar un paso a ella, 0 si no. Es pisable cuando está dentro
    de su visión, dentro del mapa, su terreno es transitable y no la ocupa nadie.
    A diferencia de 'see' (que clasifica qué hay) responde solo si se puede pasar,
    envolviendo la misma regla que usa el motor al mover (Grid.is_free)."""
    name = "free"
    arity = 2

    def evaluate(self, creature, world, args, location):
        x, y = args
        if _distance(creature, x, y) > creature.vision:
            return 0
        return 1 if world.grid.is_free(x, y) else 0


class Contaminated(Function):
    """Dice si la casilla (x, y) tiene esporas AHORA: 1 si está en la visión de la
    criatura, dentro del mapa y su terreno está contaminado; 0 si no (fuera de
    visión o de mapa -> 0). Permite esquivar las esporas antes de pisarlas, como
    'free' permite esquivar lo no pisable; 'see'/'name' no sirven porque ven una
    casilla con esporas como GROUND / el nombre del suelo (las esporas son un
    modificador del terreno)."""
    name = "contaminated"
    arity = 2

    def evaluate(self, creature, world, args, location):
        x, y = args
        if _distance(creature, x, y) > creature.vision:
            return 0
        if not world.grid.in_bounds(x, y):
            return 0
        return 1 if world.grid.terrain_at(x, y).spores is not None else 0


BASE_FUNCTIONS = [See, Name, Free, Contaminated]
