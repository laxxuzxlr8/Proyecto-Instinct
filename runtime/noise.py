"""Cuánto ruido hace cada acción, como DATOS (no como ifs).

Mismo patrón que PERCEPTIONS_TABLE: el nombre de una acción apunta a una
función que, mirando la criatura, el mundo y los argumentos, devuelve la
sonoridad (loudness) en casillas. Lo consume TurnContext.perform_action en un
único punto, así las clases de acción no se tocan: añadir una acción ruidosa
es una línea más aquí.
"""

ROAR_LOUDNESS = 8        # sonoridad fija de roar(value)
SHOOT_LOUDNESS = 15      # un disparo: casi el doble de ruidoso que un rugido

NOISE = {
    # andar = sigiloso, correr = ruidoso; el terreno modula (move_noise)
    "move":   lambda c, w, args: 2 * args[2] * w.grid.terrain_at(c.x, c.y).move_noise,
    "attack": lambda c, w, args: 3,
    # "shoot": lambda c, w, args: 15   -> se añade en el sub-proyecto 4
}
