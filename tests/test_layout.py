from app.layout import Layout, MIN_WINDOW_H


def L(gw=5, gh=3, tile_w=64, panel=200):
    return Layout(gw, gh, tile_w=tile_w, panel=panel)


def test_project_centro_del_rombo():
    lay = L()
    # origin_x = grid_h*half_w = 3*32 = 96 ; origin_y = TOP_MARGIN = TILE_H = 32
    assert lay.project(0, 0) == (96, 32)
    assert lay.project(1, 0) == (96 + 32, 32 + 16)      # (x-y)=1, (x+y)=1
    assert lay.project(0, 1) == (96 - 32, 32 + 16)
    assert lay.project(2, 1) == (96 + 32, 32 + 48)


def test_cell_corners_son_las_cuatro_esquinas():
    lay = L()
    cx, cy = lay.project(2, 1)
    top, right, bottom, left = lay.cell_corners(2, 1)
    assert top == (cx, cy - 16) and bottom == (cx, cy + 16)
    assert right == (cx + 32, cy) and left == (cx - 32, cy)


def test_unproject_es_el_inverso_de_project():
    lay = L()
    for x in range(5):
        for y in range(3):
            assert lay.unproject(*lay.project(x, y)) == (x, y)


def test_unproject_fuera_de_la_grilla_es_none():
    lay = L()
    assert lay.unproject(-500, -500) is None
    assert lay.unproject(100000, 100000) is None


def test_tamano_de_viewport_y_ventana():
    lay = L()
    assert lay.grid_pixels_width == (5 + 3) * 32        # 256
    assert lay.window_width == 256 + 200
    # window_height = max(alto iso, MIN_WINDOW_H); el iso = 32 + 7*16 + 16 = 160
    assert lay.window_height == max(32 + 7 * 16 + 16, MIN_WINDOW_H)


def test_window_height_grande_usa_el_alto_iso():
    lay = L(30, 30, tile_w=64)                           # mapa grande: el iso manda
    iso = 32 + (30 + 30 - 1) * 16 + 16
    assert iso > MIN_WINDOW_H and lay.window_height == iso


def test_panel_rect_anclado_al_viewport():
    lay = L()
    assert lay.panel_rect() == (256, 0, 200, lay.window_height)


def test_tile_w_se_autoajusta_si_no_se_pasa():
    lay = Layout(10, 10)                 # sin tile_w
    assert 24 <= lay.TILE_W <= 128
    assert lay.grid_pixels_width <= 1100


def test_panel_items_cuenta_filas_y_no_se_solapan():
    lay = L()
    items = lay.panel_items(2, 1)
    assert [k for k, _i, _r in items] == ["species", "species", "map"]
    ys = [r[1] for _k, _i, r in items]
    assert ys == sorted(ys) and len(set(ys)) == 3


def test_panel_item_at_detecta_la_fila():
    lay = L()
    items = lay.panel_items(2, 1)
    _kind, _index, (rx, ry, rw, rh) = items[1]
    assert lay.panel_item_at(rx + 1, ry + 1, 2, 1) == ("species", 1)
    assert lay.panel_item_at(0, 0, 2, 1) is None


def test_panel_buttons_por_fase():
    lay = L(5, 7)
    assert [b[0] for b in lay.panel_buttons("preparation")] == ["play"]
    run = lay.panel_buttons("running")
    assert [b[0] for b in run] == ["pause", "step", "speed:2", "speed:10", "speed:30", "restart"]
    ys = [rect[1] for _id, rect, _label in run]
    assert ys == sorted(ys) and len(set(ys)) == len(ys)


def test_panel_button_at_detecta_el_boton():
    lay = L(5, 7)
    _id, (rx, ry, rw, rh), _label = lay.panel_buttons("running")[0]
    assert lay.panel_button_at(rx + 1, ry + 1, "running") == "pause"
    assert lay.panel_button_at(0, 0, "running") is None


def test_log_rect_entre_estado_y_botones_en_running():
    lay = L(13, 7, tile_w=None)
    x, y, w, h = lay.log_rect("running")
    primer_boton_y = lay.panel_buttons("running")[0][1][1]
    assert h > 0 and y < primer_boton_y
