from app.layout import Layout


def test_cell_rect():
    lay = Layout(5, 3, cell=32, panel=200)
    assert lay.cell_rect(0, 0) == (0, 0, 32, 32)
    assert lay.cell_rect(2, 1) == (64, 32, 32, 32)


def test_tamano_de_ventana():
    lay = Layout(5, 3, cell=32, panel=200)
    assert lay.grid_pixels_width == 160
    assert lay.window_width == 360        # 5*32 + 200
    assert lay.window_height == 96        # 3*32


def test_panel_rect():
    lay = Layout(5, 3, cell=32, panel=200)
    assert lay.panel_rect() == (160, 0, 200, 96)
