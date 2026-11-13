"""Geometría de la ventana: convierte casillas en rectángulos de píxeles.

No depende de pygame: solo calcula posiciones y tamaños, para poder probarla
sin abrir ninguna ventana.
"""


class Layout:
    def __init__(self, grid_width, grid_height, cell=32, panel=200):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.cell = cell
        self.panel = panel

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
