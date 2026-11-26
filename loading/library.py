"""El catálogo de lo cargado y el orquestador que recorre los directorios.

Carga, en orden, los terrenos, objetos, mapas y criaturas de una carpeta. Lo que
carga bien queda disponible; lo que falla se acumula como LoadError (con su
archivo y su línea) y la carga continúa con el resto.
"""
from pathlib import Path

from language.compiler import compile_creature
from language.errors import CompileError
from loading.errors import LoadError
from loading.elements import load_terrain, load_object
from loading.maps import load_map


# Raíz del proyecto, deducida de la ubicación de este módulo (loading/library.py ->
# sube dos niveles). Así la carga no depende del directorio de trabajo: funciona
# igual aunque la app se lance desde otra carpeta o desde un clon recién bajado.
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Library:
    def __init__(self):
        self.terrains = []           # en orden de carga
        self.objects = []
        self.maps = []
        self.species = []
        self.terrain_by_char = {}
        self.object_by_char = {}

    @property
    def first_terrain(self):
        return self.terrains[0] if self.terrains else None

    def _check_char_free(self, char, filename):
        if char in self.terrain_by_char or char in self.object_by_char:
            raise LoadError(filename, None, f"char repetido: {char!r}")

    def add_terrain(self, terrain, filename):
        self._check_char_free(terrain.char, filename)
        self.terrains.append(terrain)
        self.terrain_by_char[terrain.char] = terrain

    def add_object(self, obj, filename):
        self._check_char_free(obj.char, filename)
        self.objects.append(obj)
        self.object_by_char[obj.char] = obj

    def add_map(self, map_def):
        self.maps.append(map_def)

    def add_species(self, species):
        self.species.append(species)


def load_directory(root=None):
    root = Path(root) if root is not None else PROJECT_ROOT
    library = Library()
    errors = []

    def cargar(subdir, patron, accion):
        for path in sorted((root / subdir).glob(patron)):
            try:
                accion(path, path.read_text(encoding="utf-8"))
            except LoadError as error:
                errors.append(error)

    cargar("terrains", "*.te", lambda p, t: library.add_terrain(load_terrain(t, p.name), p.name))
    cargar("objects", "*.ob", lambda p, t: library.add_object(load_object(t, p.name), p.name))
    cargar("maps", "*.map", lambda p, t: library.add_map(load_map(t, library, p.name)))

    for path in sorted((root / "creatures").glob("*.ins")):
        try:
            library.add_species(compile_creature(path.read_text(encoding="utf-8")))
        except CompileError as error:
            errors.append(LoadError(path.name, error.location.line, error.message))

    return library, errors
