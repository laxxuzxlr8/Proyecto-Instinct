"""El mundo: envuelve la grilla y guarda el estado que las acciones y las
percepciones necesitan (criaturas vivas, aleatoriedad, rugidos, registro).

La aleatoriedad sale de un único generador con semilla para que una misma
simulación se pueda repetir idéntica.
"""
import random

from world.entities import Creature


class World:
    def __init__(self, grid, seed=0):
        self.grid = grid
        self.creatures = []          # criaturas vivas
        self.rng = random.Random(seed)
        self.tick = 0
        self.roars_prev = []         # [(x, y, text)] que se oyen este turno
        self.roars_current = []      # [(x, y, text)] emitidos en este tick
        self.log = []                # [(nombre, valor)] de los say

    def add_creature(self, creature, x, y):
        self.grid.place(creature, x, y)
        self.creatures.append(creature)

    def remove_creature(self, creature):
        if creature.x is not None:
            self.grid.remove(creature.x, creature.y)
        if creature in self.creatures:
            self.creatures.remove(creature)

    def spawn(self, species, x, y, health):
        child = Creature(species, x, y)
        child.health = health
        self.grid.place(child, x, y)
        self.creatures.append(child)
        return child

    def record_roar(self, creature, text):
        self.roars_current.append((creature.x, creature.y, text))

    def log_say(self, creature, value):
        self.log.append((creature.name, value))

    def age_and_cull(self):
        for creature in list(self.creatures):       # copia: vamos a mutar la lista
            creature.health -= 1
            creature.age += 1
            if creature.health <= 0 or creature.age >= creature.lifespan:
                self.remove_creature(creature)
