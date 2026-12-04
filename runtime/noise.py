"""Cuánto ruido hace cada acción, como DATOS (no como ifs).

Mismo patrón que PERCEPTIONS_TABLE: el nombre de una acción apunta a una
función que, mirando la criatura, el mundo y los argumentos, devuelve la
sonoridad (loudness) en casillas. Lo consume TurnContext.perform_action en un
único punto, así las clases de acción no se tocan: añadir una acción ruidosa
es una línea más aquí.
"""
import math

ROAR_LOUDNESS = 8        # sonoridad fija de roar(value)
SHOOT_LOUDNESS = 15      # un disparo: casi el doble de ruidoso que un rugido

NOISE = {
    # andar = sigiloso, correr = ruidoso; el terreno modula (move_noise)
    "move":   lambda c, w, args: 2 * args[2] * w.grid.terrain_at(c.x, c.y).move_noise,
    "attack": lambda c, w, args: 3,
    # roar y shoot NO están aquí: los emiten World.record_roar/record_shot porque
    # llevan datos (el mensaje del rugido) o son condicionales (shoot solo con bala).
}


def noise_field(sounds, width, height):
    """Intensidad de ruido percibida por casilla, como la oirian las criaturas.

    Cada sonido es una fuente puntual (x, y, loudness, ...) cuyo nivel decae 1 por
    casilla de distancia Chebyshev (nivel = loudness - distancia). Una casilla se
    queda con el MAXIMO nivel de todas las fuentes (no la suma): es justo el modelo
    de 'sonido dominante' que usan las percepciones, pero sin el tope de oido de
    cada criatura. Devuelve un dict disperso {(x, y): nivel} solo con niveles > 0,
    acotado al tablero width x height. Funcion pura: ni azar ni estado ni pygame.
    """
    campo = {}
    for (x, y, loudness, _value, _kind) in sounds:
        alcance = math.ceil(loudness) - 1        # distancia maxima con nivel > 0
        if alcance < 0:
            continue
        for dy in range(-alcance, alcance + 1):
            cy = y + dy
            if cy < 0 or cy >= height:
                continue
            for dx in range(-alcance, alcance + 1):
                cx = x + dx
                if cx < 0 or cx >= width:
                    continue
                nivel = loudness - max(abs(dx), abs(dy))
                if nivel > 0 and nivel > campo.get((cx, cy), 0):
                    campo[(cx, cy)] = nivel
    return campo
