"""Geometría de la ventana: convierte casillas en rectángulos de píxeles.

No depende de pygame: solo calcula posiciones y tamaños, para poder probarla
sin abrir ninguna ventana.
"""

PANEL_PAD = 10
ROW_H = 28
BTN_H = 30
PANEL = 260
MAX_GRID_W = 1024
MAX_GRID_H = 720
MIN_CELL = 8
MAX_CELL = 64
LOG_LINE_H = 20


class Layout:
    def __init__(self, grid_width, grid_height, cell=None, panel=PANEL):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.panel = panel
        if cell is None:
            cell = min(MAX_GRID_W // grid_width, MAX_GRID_H // grid_height)
            cell = max(MIN_CELL, min(cell, MAX_CELL))
        self.cell = cell

    @property
    def grid_pixels_width(self):
        return self.grid_width * self.cell

    @property
    def window_width(self):
        return self.grid_pixels_width + self.panel

    @property
    def window_height(self):
        return self.grid_height * self.cell

    def cell_rect(self, x, y):
        return (x * self.cell, y * self.cell, self.cell, self.cell)

    def panel_rect(self):
        return (self.grid_pixels_width, 0, self.panel, self.window_height)

    def cell_at_pixel(self, px, py):
        if not (0 <= px < self.grid_pixels_width and 0 <= py < self.window_height):
            return None                              # en el panel o fuera
        return (px // self.cell, py // self.cell)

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
