"""Geometría de la ventana: proyección isométrica de casillas a píxeles.

Separa tres espacios: mundo (casilla x,y) -> iso (píxel plano del mundo iso)
-> pantalla (iso menos cámara, por zoom, más origen). Hoy cámara=(0,0) y zoom=1,
así que la futura cámara solo tocará la última etapa. Sin pygame: pura geometría,
probable sin abrir ninguna ventana.
"""

PANEL_PAD = 10
ROW_H = 28
BTN_H = 30
PANEL = 260
LOG_LINE_H = 20

MIN_TILE_W = 24
MAX_TILE_W = 128
MAX_VIEW_W = 1100
MAX_VIEW_H = 740
MIN_WINDOW_H = 360     # suelo de alto: el panel (botones apilados) debe caber aunque el mapa sea bajo


def _auto_tile_w(grid_width, grid_height):
    span = grid_width + grid_height
    by_w = 2 * MAX_VIEW_W // span          # span*half_w <= MAX_VIEW_W
    by_h = 4 * MAX_VIEW_H // span          # span*half_h <= MAX_VIEW_H (half_h = tile_w//4)
    tile_w = max(MIN_TILE_W, min(by_w, by_h, MAX_TILE_W))
    return tile_w - (tile_w % 2)           # par, para que half_w/half_h sean enteros


class Layout:
    def __init__(self, grid_width, grid_height, tile_w=None, panel=PANEL):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.panel = panel
        self.TILE_W = _auto_tile_w(grid_width, grid_height) if tile_w is None else tile_w
        self.TILE_H = self.TILE_W // 2

    @property
    def half_w(self):
        return self.TILE_W // 2

    @property
    def half_h(self):
        return self.TILE_H // 2

    @property
    def TOP_MARGIN(self):
        return self.TILE_H

    @property
    def TILE_SKIRT(self):
        return self.TILE_H // 2

    @property
    def iso_origin(self):
        # desplaza el diamante para que la casilla más a la izquierda (0, gh-1)
        # quede pegada al borde izquierdo del viewport, y deja hueco arriba.
        ox = self.grid_height * self.half_w
        oy = self.TOP_MARGIN
        return (ox, oy)

    def project(self, x, y):
        ox, oy = self.iso_origin
        return (ox + (x - y) * self.half_w, oy + (x + y) * self.half_h)

    def cell_corners(self, x, y):
        cx, cy = self.project(x, y)
        return [(cx, cy - self.half_h), (cx + self.half_w, cy),
                (cx, cy + self.half_h), (cx - self.half_w, cy)]

    def unproject(self, sx, sy):
        ox, oy = self.iso_origin
        rx = (sx - ox) / self.half_w
        ry = (sy - oy) / self.half_h
        x = round((rx + ry) / 2)
        y = round((ry - rx) / 2)
        if 0 <= x < self.grid_width and 0 <= y < self.grid_height:
            return (x, y)
        return None

    def iso_bounds(self):
        span = self.grid_width + self.grid_height
        return (span * self.half_w, span * self.half_h)

    @property
    def grid_pixels_width(self):
        return (self.grid_width + self.grid_height) * self.half_w

    @property
    def window_width(self):
        return self.grid_pixels_width + self.panel

    @property
    def window_height(self):
        span = self.grid_width + self.grid_height
        iso = self.TOP_MARGIN + (span - 1) * self.half_h + self.TILE_SKIRT
        return max(iso, MIN_WINDOW_H)      # la ventana cabe el mayor de mapa iso o panel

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
