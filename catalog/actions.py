from language.errors import InstinctRuntimeError


def _require_int(value, location):
    if isinstance(value, bool) or not isinstance(value, int):
        raise InstinctRuntimeError(
            location, f"action expects an integer, got {type(value).__name__}")


def _require_direction(dx, dy, location):
    for d in (dx, dy):
        if d not in (-1, 0, 1):
            raise InstinctRuntimeError(location, f"direction out of range (must be -1, 0 or 1), got {d!r}")


def _apply_hit(creature, world, target, damage):
    """Aplica 'damage' a un objetivo (criatura, objeto o terreno) y gestiona la
    muerte y la mordida cuando el objetivo es una criatura."""
    target.damage(damage)
    if target in world.creatures:
        if target.reserve <= 0:
            world.kill_creature(target, killer=creature)
        elif creature.infected and not target.infected:
            world.try_bite(creature, target)


def _strike(creature, world, dx, dy, damage, location):
    """Golpea la casilla objetivo (criatura, objeto o terreno) y le quita
    'damage'. (0,0) apunta al terreno bajo la criatura. Fuera del mapa no hace
    nada. Una criatura que quede sin vida muere en el acto."""
    if dx == 0 and dy == 0:
        target = world.grid.terrain_at(creature.x, creature.y)
    else:
        tx, ty = creature.x + dx, creature.y + dy
        if not world.grid.in_bounds(tx, ty):
            return
        target = world.grid.occupant_at(tx, ty) or world.grid.terrain_at(tx, ty)
    _apply_hit(creature, world, target, damage)


class Action:
    """Clase base de las acciones del lenguaje (move, attack, ...).

    Lleva los metadatos que identifican la acción: su nombre y cuántos
    argumentos recibe. Añadir una acción nueva al lenguaje es escribir una
    subclase más, sin tocar el parser ni el checker.
    """
    name: str = ""
    arity: int = 0

    def apply(self, creature, world, args, location) -> bool:
        """Valida los argumentos, aplica el efecto y devuelve True si consume
        el turno (todas menos say)."""
        raise NotImplementedError


class Move(Action):
    name = "move"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, speed = args
        _require_int(dx, location); _require_int(dy, location); _require_int(speed, location)
        _require_direction(dx, dy, location)
        for _ in range(speed):
            nx, ny = creature.x + dx, creature.y + dy
            if not world.grid.is_free(nx, ny):
                break                       # se detiene antes de lo no pisable
            world.grid.remove(creature.x, creature.y)
            world.grid.place(creature, nx, ny)
        return True


class Attack(Action):
    name = "attack"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, damage = args
        _require_int(dx, location); _require_int(dy, location); _require_int(damage, location)
        _require_direction(dx, dy, location)
        _strike(creature, world, dx, dy, damage, location)
        if dx != 0 or dy != 0:              # el empuje visual solo tiene sentido con dirección
            world.emit_fx("lunge", creature.x, creature.y, creature.x + dx, creature.y + dy)
        return True


class Consume(Action):
    name = "consume"
    arity = 4

    def apply(self, creature, world, args, location):
        dx, dy, damage, heal = args
        for value in (dx, dy, damage, heal):
            _require_int(value, location)
        _require_direction(dx, dy, location)
        _strike(creature, world, dx, dy, damage, location)
        creature.health += heal             # sin tope: lo decide quien programa
        return True


class Reproduce(Action):
    name = "reproduce"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, health = args
        _require_int(dx, location); _require_int(dy, location); _require_int(health, location)
        _require_direction(dx, dy, location)
        tx, ty = creature.x + dx, creature.y + dy
        if creature.health > health and world.grid.is_free(tx, ty):
            creature.health -= health
            world.spawn(creature.species, tx, ty, health)
            world.log_event("birth", creature.name, "se reprodujo")
        return True                         # consume el turno aunque aborte


class Build(Action):
    name = "build"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, amount = args
        _require_int(dx, location); _require_int(dy, location); _require_int(amount, location)
        _require_direction(dx, dy, location)
        tx, ty = creature.x + dx, creature.y + dy
        if creature.health > amount and world.grid.is_free(tx, ty):
            creature.health -= amount
            world.build_barricade(tx, ty, amount)
        return True                         # consume el turno aunque aborte


class Trap(Action):
    name = "trap"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, amount = args
        _require_int(dx, location); _require_int(dy, location); _require_int(amount, location)
        _require_direction(dx, dy, location)
        tx, ty = creature.x + dx, creature.y + dy
        if creature.health > amount and world.grid.is_free(tx, ty):
            creature.health -= amount
            world.place_trap(tx, ty, amount, creature.species.faction)
        return True                         # consume el turno aunque aborte


class Stock(Action):
    name = "stock"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, amount = args
        _require_int(dx, location); _require_int(dy, location); _require_int(amount, location)
        _require_direction(dx, dy, location)
        if amount > 0 and creature.health > amount:     # amount>0: no drena la estructura
            world.stock_into(creature, creature.x + dx, creature.y + dy, amount)
        return True                                     # consume el turno aunque aborte


class Reload(Action):
    name = "reload"
    arity = 2

    def apply(self, creature, world, args, location):
        dx, dy = args
        _require_int(dx, location); _require_int(dy, location)
        _require_direction(dx, dy, location)
        world.reload_from(creature, creature.x + dx, creature.y + dy)
        return True                                     # consume el turno aunque aborte


class Shoot(Action):
    name = "shoot"
    arity = 3

    def apply(self, creature, world, args, location):
        dx, dy, damage = args
        _require_int(dx, location); _require_int(dy, location); _require_int(damage, location)
        _require_direction(dx, dy, location)
        if creature.ammo <= 0:
            return True                 # gatillo en seco: consume turno, sin bala ni ruido
        if dx == 0 and dy == 0:
            return True                 # sin dirección no hay disparo (ni gasto ni ruido)
        creature.ammo -= 1
        world.record_shot(creature)     # el estruendo, solo al disparar de verdad
        ix, iy = creature.x, creature.y          # extremo de la trazadora: donde para la bala
        for step in range(1, creature.vision + 1):
            tx, ty = creature.x + dx * step, creature.y + dy * step
            if not world.grid.in_bounds(tx, ty):
                break                   # bala perdida fuera del mapa
            ix, iy = tx, ty
            occupant = world.grid.occupant_at(tx, ty)
            if occupant is not None:
                _apply_hit(creature, world, occupant, damage)
                break                   # se detiene en el primer ocupante
        world.emit_fx("tracer", creature.x, creature.y, ix, iy)
        return True


class Roar(Action):
    name = "roar"
    arity = 1

    def apply(self, creature, world, args, location):
        world.record_roar(creature, args[0])    # acepta cualquier tipo
        return True


class Say(Action):
    name = "say"
    arity = 1

    def apply(self, creature, world, args, location):
        world.log_say(creature, args[0])        # acepta cualquier tipo
        return False                            # única acción que no consume turno


class Wait(Action):
    name = "wait"
    arity = 1

    def apply(self, creature, world, args, location):
        n = args[0]
        _require_int(n, location)
        creature.asleep_turns = max(n, 1) - 1   # n<1 cuenta como 1
        return True


BASE_ACTIONS = [Move, Attack, Consume, Reproduce, Roar, Say, Wait, Build, Shoot, Trap, Stock, Reload]
