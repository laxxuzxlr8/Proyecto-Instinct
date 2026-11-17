"""Geometría de la ventana: proyección isométrica de casillas a píxeles.

El área de juego (viewport) es de tamaño fijo y se mira a través de una Camera
(pan + zoom); el panel va a su derecha. La geometría iso se calcula a un tamaño
de tile BASE y la cámara aplica la etapa final a pantalla. Sin pygame.
"""
from app.camera import Camera

PANEL_PAD = 10
ROW_H = 28
BTN_H = 30
PANEL = 260
LOG_LINE_H = 20

VIEWPORT_W = 1000
VIEWPORT_H = 720
BASE_TILE_W = 128          # tamaño base del tile; los sprites se escalan a base*zoom


class Layout:
    def __init__(self, grid_width, grid_height, panel=PANEL):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.panel = panel
        self.base_half_w = BASE_TILE_W // 2
        self.base_half_h = BASE_TILE_W // 4
        self.camera = Camera(VIEWPORT_W, VIEWPORT_H)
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
        return 0 <= sx < VIEWPORT_W and 0 <= sy < VIEWPORT_H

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
        return VIEWPORT_W

    @property
    def window_width(self):
        return VIEWPORT_W + self.panel

    @property
    def window_height(self):
        return VIEWPORT_H

    def panel_rect(self):
        return (self.grid_pixels_width, 0, self.panel, self.window_height)

    def panel_items(self, species_count, map_count):
        items = []
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        y = PANEL_PAD + ROW_H                         # deja una cabecera "ESPECIES"
        for i in range(species_count):
            items.append(("species", i, (x, y, w, ROW_H - 4)))
            y += ROW_H
        y += ROW_H                                    # cabecera "MAPAS"
        for i in range(map_count):
            items.append(("map", i, (x, y, w, ROW_H - 4)))
            y += ROW_H
        return items

    def panel_item_at(self, px, py, species_count, map_count):
        for kind, index, (rx, ry, rw, rh) in self.panel_items(species_count, map_count):
            if rx <= px < rx + rw and ry <= py < ry + rh:
                return (kind, index)
        return None

    def panel_buttons(self, phase):
        ids = {
            "preparation": [("play", "Play")],
            "running": [("pause", "Pausa"), ("step", "Paso"),
                        ("speed:2", "2x"), ("speed:10", "10x"), ("speed:30", "30x"),
                        ("restart", "Reiniciar")],
        }[phase]
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        y = self.window_height - PANEL_PAD - BTN_H * len(ids)   # apilados en la parte baja
        out = []
        for btn_id, label in ids:
            out.append((btn_id, (x, y, w, BTN_H - 4), label))
            y += BTN_H
        return out

    def panel_button_at(self, px, py, phase):
        for btn_id, (rx, ry, rw, rh), _label in self.panel_buttons(phase):
            if rx <= px < rx + rw and ry <= py < ry + rh:
                return btn_id
        return None

    def log_rect(self, phase, species_count=0, map_count=0):
        x = self.grid_pixels_width + PANEL_PAD
        w = self.panel - 2 * PANEL_PAD
        if phase == "preparation":
            items = self.panel_items(species_count, map_count)
            top = (items[-1][2][1] + ROW_H) if items else (PANEL_PAD + ROW_H)
        else:
            top = PANEL_PAD + LOG_LINE_H + 6              # bajo la línea de estado
        bottom = self.panel_buttons(phase)[0][1][1] - PANEL_PAD   # encima del primer botón
        return (x, top, w, max(0, bottom - top))
