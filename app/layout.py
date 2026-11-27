"""Geometría de la ventana: proyección isométrica de casillas a píxeles.

El área de juego (viewport) es de tamaño fijo y se mira a través de una Camera
(pan + zoom); el panel va a su derecha. La geometría iso se calcula a un tamaño
de tile BASE y la cámara aplica la etapa final a pantalla. Sin pygame.
"""
from app.camera import Camera

PANEL_PAD = 10
ROW_H = 28
BTN_H = 30
BTN_GAP = 6                # hueco entre botones de la rejilla de simulación
PANEL = 260
LOG_LINE_H = 20
INSPECTOR_LINES = 16

VIEWPORT_W = 1000
VIEWPORT_H = 720
BASE_TILE_W = 128          # tamaño base del tile; los sprites se escalan a base*zoom


class Layout:
    def __init__(self, grid_width, grid_height, viewport_w=VIEWPORT_W,
                 viewport_h=VIEWPORT_H, panel=PANEL):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.viewport_w = viewport_w
        self.viewport_h = viewport_h
        self.panel = panel
        self.base_half_w = BASE_TILE_W // 2
        self.base_half_h = BASE_TILE_W // 4
        self.camera = Camera(viewport_w, viewport_h)
        self.camera.fit(*self.map_size())

    def map_size(self):
        """Tamaño del diamante completo del mapa en iso_base (para encuadrar/limitar)."""
        span = self.grid_width + self.grid_height
        return (span * self.base_half_w, span * self.base_half_h)

    def iso_base(self, x, y):
        """Píxel iso de la casilla a tamaño base (el mapa ocupa [0,map_w]x[0,map_h])."""
        ox = self.grid_height * self.base_half_w
        oy = self.base_half_h
        return (ox + (x - y) * self.base_half_w, oy + (x + y) * self.base_half_h)

    def project(self, x, y):
        sx, sy = self.camera.world_to_screen(*self.iso_base(x, y))
        return (round(sx), round(sy))

    def cell_corners(self, x, y):
        bx, by = self.iso_base(x, y)
        esquinas = [(bx, by - self.base_half_h), (bx + self.base_half_w, by),
                    (bx, by + self.base_half_h), (bx - self.base_half_w, by)]
        return [tuple(round(v) for v in self.camera.world_to_screen(ix, iy))
                for ix, iy in esquinas]

    def in_viewport(self, sx, sy):
        """Indica si el punto de pantalla cae en el área de juego y no en el panel.

        El panel es una franja fija a la derecha; sus clics no pertenecen al mundo.
        """
        return 0 <= sx < self.viewport_w and 0 <= sy < self.viewport_h

    def unproject(self, sx, sy):
        if not self.in_viewport(sx, sy):
            return None
        ix, iy = self.camera.screen_to_world(sx, sy)
        ox = self.grid_height * self.base_half_w
        oy = self.base_half_h
        rx = (ix - ox) / self.base_half_w
        ry = (iy - oy) / self.base_half_h
        x = round((rx + ry) / 2)
        y = round((ry - rx) / 2)
        if 0 <= x < self.grid_width and 0 <= y < self.grid_height:
            return (x, y)
        return None

    @property
    def half_w(self):
        return max(1, round(self.base_half_w * self.camera.zoom))

    @property
    def half_h(self):
        return max(1, round(self.base_half_h * self.camera.zoom))

    @property
    def TILE_W(self):
        return max(1, round(BASE_TILE_W * self.camera.zoom))

    @property
    def grid_pixels_width(self):
        return self.viewport_w

    @property
    def window_width(self):
        return self.viewport_w + self.panel

    @property
    def window_height(self):
        return self.viewport_h

    def panel_rect(self):
        return (self.grid_pixels_width, 0, self.panel, self.window_height)

    def panel_rows(self, entries):
        """Apila las filas del panel (una por entrada de panel_entries) y da el
        rect de cada una. Devuelve [(entry, (x, y, w, h))]."""
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        y = PANEL_PAD
        rows = []
        for entry in entries:
            rows.append((entry, (x, y, w, ROW_H - 4)))
            y += ROW_H
        return rows

    def panel_hit(self, entries, px, py):
        """Devuelve ('species'|'map', lib_index) de la fila clicada, o None. Los
        títulos y las cabeceras de facción no son clicables."""
        for entry, (rx, ry, rw, rh) in self.panel_rows(entries):
            if entry[0] in ("species", "map") and rx <= px < rx + rw and ry <= py < ry + rh:
                return (entry[0], entry[1])
        return None

    def panel_buttons(self, phase):
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        if phase == "preparation":
            y = self.window_height - PANEL_PAD - BTN_H
            return [("play", (x, y, w, BTN_H - 4), "Play")]
        # running: rejilla 2x2 anclada abajo (titulo "Simulacion" en la linea de encima).
        col1 = round(w * 0.40)                 # columna izquierda: Pausa / Reiniciar
        col2 = w - col1 - BTN_GAP              # columna derecha: Paso / 3 velocidades
        speed_w = (col2 - 2 * BTN_GAP) // 3
        row_a = self.window_height - PANEL_PAD - 2 * BTN_H
        row_b = row_a + BTN_H
        x2 = x + col1 + BTN_GAP
        return [
            ("pause",   (x, row_a, col1, BTN_H - 4), "Pausa"),
            ("step",    (x2, row_a, col2, BTN_H - 4), "Paso"),
            ("speed:1", (x2, row_b, speed_w, BTN_H - 4), "1x"),
            ("speed:2", (x2 + speed_w + BTN_GAP, row_b, speed_w, BTN_H - 4), "2x"),
            ("speed:4", (x2 + 2 * (speed_w + BTN_GAP), row_b, speed_w, BTN_H - 4), "4x"),
            ("restart", (x, row_b, col1, BTN_H - 4), "Reiniciar"),
        ]

    def buttons_block_top(self, phase):
        """Y del tope del bloque de botones: en running, encima del título
        'Simulación' (una línea sobre la fila de arriba); en preparation, el Play."""
        if phase == "preparation":
            return self.window_height - PANEL_PAD - BTN_H
        row_a = self.window_height - PANEL_PAD - 2 * BTN_H
        return row_a - LOG_LINE_H

    def panel_button_at(self, px, py, phase):
        for btn_id, (rx, ry, rw, rh), _label in self.panel_buttons(phase):
            if rx <= px < rx + rw and ry <= py < ry + rh:
                return btn_id
        return None

    def center_on_cell(self, gx, gy):
        """Centra la cámara en la casilla (gx, gy) (acepta flotantes para seguir el
        deslizamiento de una criatura)."""
        self.camera.center_on(*self.iso_base(gx, gy))

    def inspector_rect(self):
        """Rect de contenido del inspector (bajo su título 'Inspector')."""
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        y = PANEL_PAD + LOG_LINE_H + 6 + LOG_LINE_H      # bajo la línea de estado + título
        return (x, y, w, INSPECTOR_LINES * LOG_LINE_H)

    def log_rect(self, phase, entries=(), inspecting=False):
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        if phase == "preparation":
            rows = self.panel_rows(entries)
            top = (rows[-1][1][1] + ROW_H) if rows else (PANEL_PAD + ROW_H)
        elif inspecting:
            _ix, iy, _iw, ih = self.inspector_rect()
            top = iy + ih + PANEL_PAD + LOG_LINE_H        # bajo el inspector + su título 'Log'
        else:
            top = PANEL_PAD + LOG_LINE_H + 6 + LOG_LINE_H # bajo estado + título 'Log'
        bottom = self.buttons_block_top(phase) - PANEL_PAD
        return (x, top, w, max(0, bottom - top))
