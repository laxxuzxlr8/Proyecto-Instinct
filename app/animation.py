"""Interpolación de movimiento entre ticks: estado visual derivado, puro.

El modelo avanza a ticks discretos; esta clase recuerda, por criatura, de qué
casilla a cuál se movió en el último tick y cuánto tiempo lleva, para que el
render la dibuje deslizándose en vez de saltar. No usa pygame ni la geometría de
la ventana: solo coordenadas de casilla (flotantes) y un reloj en milisegundos.
"""


class MovementAnimator:
    SLIDE_MS = 250        # duración fija del deslizamiento (igual en automático y Paso)

    def __init__(self):
        self._from = {}          # {criatura: (x, y)} foto tomada antes del tick
        self.transitions = {}    # {criatura: (fx, fy, tx, ty)} del último tick
        self.clock_ms = self.SLIDE_MS   # arranca en reposo (sin deslizamiento pendiente)

    def begin_tick(self, creatures):
        """Fotografía la posición de cada criatura viva ANTES de ejecutar el tick."""
        self._from = {c: (c.x, c.y) for c in creatures}

    def end_tick(self, creatures):
        """Tras el tick, arma la transición de cada criatura viva ahora y reinicia
        el reloj. Una nacida este tick (sin foto previa) no se desliza (desde ==
        hasta); las que murieron no entran, así dejan de dibujarse."""
        self.transitions = {c: (*self._from.get(c, (c.x, c.y)), c.x, c.y) for c in creatures}
        self.clock_ms = 0

    def advance(self, dt_ms):
        self.clock_ms = min(self.clock_ms + dt_ms, self.SLIDE_MS)

    @property
    def alpha(self):
        return self.clock_ms / self.SLIDE_MS

    def pos_of(self, creature):
        """Posición flotante (en casillas) interpolada entre origen y destino, o
        None si esta criatura no tiene transición (desconocida)."""
        t = self.transitions.get(creature)
        if t is None:
            return None
        fx, fy, tx, ty = t
        a = self.alpha
        return (fx + a * (tx - fx), fy + a * (ty - fy))
