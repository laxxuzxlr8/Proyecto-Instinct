"""Corre una simulación de Instinct desde la terminal, sin interfaz.

Carga los archivos del mundo del directorio actual, monta un mapa, coloca unas
criaturas y avanza varios ticks mostrando la grilla en texto. La vista dibuja
cada criatura con la inicial de su especie, los objetos con su char y, si no hay
nada, el char del terreno.

Uso: python run.py [ticks]
"""
import sys

from loading.library import load_directory
from world.world import World
from world.entities import Creature
from runtime.simulation import Simulation


def render(world):
    grid = world.grid
    lineas = []
    for y in range(grid.height):
        fila = []
        for x in range(grid.width):
            occupant = grid.occupant_at(x, y)
            if occupant is None:
                fila.append(grid.terrain_at(x, y).display_char)
            elif occupant in world.creatures:
                fila.append(occupant.species.name[0])
            else:
                fila.append(occupant.char)
        lineas.append("".join(fila))
    return "\n".join(lineas)


def especie(library, nombre):
    for species in library.species:
        if species.name == nombre:
            return species
    raise SystemExit(f"no se cargó la especie {nombre!r}")


def _nearest_free(grid, x, y):
    """Casilla libre más cercana a (x,y) por anillos de distancia Chebyshev
    (la propia si ya lo está); None si el mapa no tuviera ninguna libre."""
    if grid.is_free(x, y):
        return x, y
    for r in range(1, grid.width + grid.height + 1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if max(abs(dx), abs(dy)) == r and grid.is_free(x + dx, y + dy):
                    return x + dx, y + dy
    return None


def build_demo_world(library, seed=7):
    """Monta el mundo de la demo: primer mapa + criaturas de las tres facciones en
    su zona. Si la casilla objetivo está ocupada (p.ej. un objeto del mapa), se usa
    la libre más cercana, así la demo nunca revienta por una colocación inválida."""
    world = World(library.maps[0].build_grid(library), seed=seed)
    plan = [("Runner", 5, 30), ("Runner", 7, 29), ("Clicker", 4, 31),   # Cordyceps (izquierda)
            ("Soldier", 34, 31),                                        # Fireflies (abajo)
            ("Scavenger", 30, 6)]                                       # Hunters (derecha)
    for nombre, x, y in plan:
        celda = _nearest_free(world.grid, x, y)
        if celda is not None:
            world.add_creature(Creature(especie(library, nombre)), *celda)
    return world


def main():
    library, errors = load_directory()
    for error in errors:
        print(f"[carga] {error}")
    if not library.maps:
        raise SystemExit("no hay mapas cargados")

    world = build_demo_world(library)
    sim = Simulation(world)
    ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for _ in range(ticks + 1):
        print(f"\n=== tick {world.tick} | vivas: {len(world.creatures)} ===")
        print(render(world))
        if world.log:
            print("último say:", world.log[-1][1])
        sim.run_tick()


if __name__ == "__main__":
    main()
