"""Lectura de terrenos (.te) y objetos (.ob): un formato clave-valor sencillo.

La primera línea útil declara el tipo y el nombre (terrain Grass / object Rock);
las siguientes son pares 'clave valor'. Los comentarios empiezan con # y las
líneas en blanco se ignoran.
"""
from world.entities import Terrain, Object, Refugio, Hive
from loading.errors import LoadError
from loading.maps import EMPTY_CELL


OBJECT_CLASSES = {"Refugio": Refugio, "Hive": Hive}    # objetos con clase propia; el resto son Object genérico


def _parse_header(text, filename):
    kind = name = None
    fields = {}                          # clave -> (valor, línea)
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):   # línea en blanco o comentario entero
            continue
        parts = line.split(None, 1)
        if kind is None:
            if len(parts) != 2:
                raise LoadError(filename, number,
                                f"se esperaba 'terrain Nombre' u 'object Nombre', no {line!r}")
            kind, name = parts[0], parts[1].strip()
            continue
        if len(parts) != 2:
            raise LoadError(filename, number, f"se esperaba 'clave valor', no {line!r}")
        key, value = parts[0], parts[1].strip()
        fields[key] = (value, number)
    if kind is None:
        raise LoadError(filename, None, "archivo vacío: falta la cabecera")
    return kind, name, fields


def _require_kind(kind, expected, filename):
    if kind != expected:
        raise LoadError(filename, None, f"se esperaba '{expected}', no {kind!r}")


def _take_char(fields, key, filename):
    if key not in fields:
        raise LoadError(filename, None, f"falta la clave {key!r}")
    value, line = fields[key]
    if len(value) != 1:
        raise LoadError(filename, line, f"{key} debe ser un solo carácter, no {value!r}")
    if value == EMPTY_CELL:
        raise LoadError(filename, line,
                        f"el char {EMPTY_CELL!r} está reservado para casillas vacías en los mapas por capas")
    return value


def _take_int(fields, key, filename):
    if key not in fields:
        raise LoadError(filename, None, f"falta la clave {key!r}")
    value, line = fields[key]
    try:
        return int(value)
    except ValueError:
        raise LoadError(filename, line, f"{key} debe ser un entero, no {value!r}")


def _take_optional_int(fields, key, default, filename):
    if key not in fields:
        return default
    value, line = fields[key]
    try:
        return int(value)
    except ValueError:
        raise LoadError(filename, line, f"{key} debe ser un entero, no {value!r}")


def _reject_unknown(fields, allowed, filename):
    for key, (_value, line) in fields.items():
        if key not in allowed:
            raise LoadError(filename, line, f"clave desconocida: {key!r}")


def load_terrain(text, filename="<terreno>"):
    kind, name, fields = _parse_header(text, filename)
    _require_kind(kind, "terrain", filename)
    char = _take_char(fields, "char", filename)
    resource_max = _take_int(fields, "resource_max", filename)
    regen = _take_int(fields, "regen", filename)
    move_noise = _take_optional_int(fields, "move_noise", 1, filename)
    conceals = bool(_take_optional_int(fields, "conceals", 0, filename))
    infectable = bool(_take_optional_int(fields, "infectable", 1, filename))
    walkable = bool(_take_optional_int(fields, "walkable", 1, filename))
    _reject_unknown(fields, {"char", "resource_max", "regen", "move_noise",
                             "conceals", "infectable", "walkable"}, filename)
    return Terrain(name, char, resource_max, regen, move_noise, conceals,
                   infectable, walkable=walkable)


def load_object(text, filename="<objeto>"):
    kind, name, fields = _parse_header(text, filename)
    _require_kind(kind, "object", filename)
    char = _take_char(fields, "char", filename)
    resource_max = _take_int(fields, "resource_max", filename)
    cls = OBJECT_CLASSES.get(name, Object)
    extras = {key: _take_optional_int(fields, key, default, filename)
              for key, default in cls.EXTRA_INT_KEYS.items()}
    _reject_unknown(fields, {"char", "resource_max", *cls.EXTRA_INT_KEYS}, filename)
    return cls(name, char, resource_max, **extras)
