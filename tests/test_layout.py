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


def test_cell_at_pixel_dentro_de_la_rejilla():
    lay = Layout(5, 3, cell=32, panel=200)
    assert lay.cell_at_pixel(0, 0) == (0, 0)
    assert lay.cell_at_pixel(70, 40) == (2, 1)     # 70//32=2, 40//32=1


def test_cell_at_pixel_en_panel_o_fuera_es_none():
    lay = Layout(5, 3, cell=32, panel=200)
    assert lay.cell_at_pixel(160, 10) is None      # 160 = inicio del panel
    assert lay.cell_at_pixel(-1, 0) is None
    assert lay.cell_at_pixel(0, 999) is None


def test_panel_items_cuenta_filas_y_no_se_solapan():
    lay = Layout(5, 3, cell=32, panel=200)
    items = lay.panel_items(2, 1)
    assert [k for k, _i, _r in items] == ["species", "species", "map"]
    ys = [r[1] for _k, _i, r in items]
    assert ys == sorted(ys) and len(set(ys)) == 3  # filas en orden, sin repetir y


def test_panel_item_at_detecta_la_fila():
    lay = Layout(5, 3, cell=32, panel=200)
    items = lay.panel_items(2, 1)
    _kind, _index, (rx, ry, rw, rh) = items[1]     # segunda especie
    assert lay.panel_item_at(rx + 1, ry + 1, 2, 1) == ("species", 1)
    assert lay.panel_item_at(0, 0, 2, 1) is None    # esquina de la rejilla, no panel
