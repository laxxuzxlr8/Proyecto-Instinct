from app.layout import Layout, VIEWPORT_W, VIEWPORT_H


def L(gw=5, gh=3, panel=200):
    return Layout(gw, gh, panel=panel)


def test_unproject_es_el_inverso_de_project_al_encuadrar():
    lay = L()
    for x in range(5):
        for y in range(3):
            assert lay.unproject(*lay.project(x, y)) == (x, y)


def test_unproject_sigue_funcionando_tras_pan_y_zoom():
    lay = L(8, 8)
    lay.camera.zoom_at(300, 300, +1)      # acerca
    lay.camera.pan_by(-40, 25)            # desplaza
    for x, y in [(0, 0), (3, 5), (7, 7)]:
        assert lay.unproject(*lay.project(x, y)) == (x, y)


def test_unproject_fuera_de_la_grilla_es_none():
    lay = L()
    assert lay.unproject(-10000, -10000) is None


def test_viewport_y_ventana_son_fijos():
    lay = L()
    assert lay.grid_pixels_width == VIEWPORT_W
    assert lay.window_width == VIEWPORT_W + 200
    assert lay.window_height == VIEWPORT_H


def test_panel_rect_anclado_al_viewport():
    lay = L()
    assert lay.panel_rect() == (VIEWPORT_W, 0, 200, VIEWPORT_H)


def test_in_viewport_separa_el_area_de_juego_del_panel():
    lay = L()
    assert lay.in_viewport(10, 10)
    assert lay.in_viewport(VIEWPORT_W - 1, VIEWPORT_H - 1)
    assert not lay.in_viewport(VIEWPORT_W, 10)        # ya es la franja del panel
    assert not lay.in_viewport(VIEWPORT_W + 50, 10)


def test_unproject_ignora_los_clics_sobre_el_panel_tras_zoom():
    lay = L(10, 10)
    lay.camera.zoom_at(VIEWPORT_W // 2, VIEWPORT_H // 2, +1)
    lay.camera.zoom_at(VIEWPORT_W // 2, VIEWPORT_H // 2, +1)   # el rombo invade el panel
    for px in range(VIEWPORT_W, VIEWPORT_W + 150, 10):
        for py in range(0, VIEWPORT_H, 40):
            assert lay.unproject(px, py) is None


def test_tile_w_escala_con_el_zoom():
    lay = L(6, 6)
    base = lay.TILE_W
    lay.camera.zoom_at(300, 300, +1)
    assert lay.TILE_W > base             # al acercar, el tile efectivo crece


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
    lay = L(13, 7)
    x, y, w, h = lay.log_rect("running")
    primer_boton_y = lay.panel_buttons("running")[0][1][1]
    assert h > 0 and y < primer_boton_y
