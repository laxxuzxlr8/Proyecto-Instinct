"""Cámara de la vista: desplazamiento (pan) y zoom sobre el mundo iso.

Trabaja en coordenadas 'iso_base' (píxeles del mundo iso a tamaño base, sin
zoom) y las transforma a pantalla: pantalla = (iso_base - pan) * zoom. Sin
pygame: pura geometría, testeable sin ventana. Es la etapa final de la
proyección; el resto del render no sabe de cámara.
"""


class Camera:
    MIN_ZOOM = 0.3
    MAX_ZOOM = 3.0
    ZOOM_STEP = 1.2
    MARGIN = 40          # px de pantalla que se permite ver fuera del mapa al desplazar

    def __init__(self, viewport_w, viewport_h):
        self.viewport_w = viewport_w
        self.viewport_h = viewport_h
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.map_w = viewport_w
        self.map_h = viewport_h

    def world_to_screen(self, ix, iy):
        return ((ix - self.pan_x) * self.zoom, (iy - self.pan_y) * self.zoom)

    def screen_to_world(self, sx, sy):
        return (sx / self.zoom + self.pan_x, sy / self.zoom + self.pan_y)

    def pan_by(self, dsx, dsy):
        """Desplaza la vista arrastrando 'dsx, dsy' px de pantalla (agarrar el mundo)."""
        self.pan_x -= dsx / self.zoom
        self.pan_y -= dsy / self.zoom
        self._clamp()

    def zoom_at(self, sx, sy, direction):
        """Zoom por pasos manteniendo fijo el punto del mundo bajo (sx, sy)."""
        wx, wy = self.screen_to_world(sx, sy)
        factor = self.ZOOM_STEP if direction > 0 else 1 / self.ZOOM_STEP
        self.zoom = max(self.MIN_ZOOM, min(self.zoom * factor, self.MAX_ZOOM))
        self.pan_x = wx - sx / self.zoom
        self.pan_y = wy - sy / self.zoom
        self._clamp()

    def center_on(self, ix, iy):
        """Coloca el pan para que el punto iso_base (ix, iy) quede en el centro del
        viewport (respetando el clamp del mapa)."""
        self.pan_x = ix - (self.viewport_w / 2) / self.zoom
        self.pan_y = iy - (self.viewport_h / 2) / self.zoom
        self._clamp()

    def fit(self, map_w, map_h):
        """Encuadra el mapa iso_base [0,map_w]x[0,map_h] centrado en el viewport."""
        self.map_w, self.map_h = map_w, map_h
        z = min(self.viewport_w / map_w, self.viewport_h / map_h)
        self.zoom = max(self.MIN_ZOOM, min(z, self.MAX_ZOOM))
        self.pan_x = map_w / 2 - (self.viewport_w / 2) / self.zoom
        self.pan_y = map_h / 2 - (self.viewport_h / 2) / self.zoom
        self._clamp()

    def _clamp(self):
        """Topa el pan para que el mapa no se pierda de la vista (con margen)."""
        for attr, span, vp in (("pan_x", self.map_w, self.viewport_w),
                               ("pan_y", self.map_h, self.viewport_h)):
            visible = vp / self.zoom
            pan = getattr(self, attr)
            if visible >= span:                 # el mapa cabe entero: centrarlo
                pan = (span - visible) / 2
            else:
                lo = -self.MARGIN / self.zoom
                hi = span - visible + self.MARGIN / self.zoom
                pan = max(lo, min(pan, hi))
            setattr(self, attr, pan)
