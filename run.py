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


def main():
    library, errors = load_directory(".")
    for error in errors:
        print(f"[carga] {error}")
    if not library.maps:
        raise SystemExit("no hay mapas cargados")

    world = World(library.maps[0].build_grid(library), seed=7)
    runner = especie(library, "Runner")
    clicker = especie(library, "Clicker")
    soldier = especie(library, "Soldier")
    scavenger = especie(library, "Scavenger")
    world.add_creature(Creature(runner), 5, 30)      # zona Cordyceps (vertice izquierdo)
    world.add_creature(Creature(runner), 7, 29)
    world.add_creature(Creature(clicker), 4, 31)
    world.add_creature(Creature(soldier), 34, 31)    # zona Fireflies (vertice inferior)
    world.add_creature(Creature(scavenger), 30, 6)   # zona Hunters (vertice derecho)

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
