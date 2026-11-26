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


_ENTRIES = [("title", "CRIATURAS"), ("faction", "cordyceps"),
            ("species", 1, "Alpha"), ("species", 0, "Beta"),
            ("title", "MAPAS"), ("map", 0, "Uno")]


def test_panel_rows_apila_una_fila_por_entrada_sin_solaparse():
    lay = L()
    rows = lay.panel_rows(_ENTRIES)
    assert [e[0] for e, _r in rows] == ["title", "faction", "species", "species", "title", "map"]
    ys = [r[1] for _e, r in rows]
    assert ys == sorted(ys) and len(set(ys)) == len(ys)


def test_panel_hit_solo_acierta_filas_clicables():
    lay = L()
    rows = lay.panel_rows(_ENTRIES)
    (_e, (rx, ry, rw, rh)) = rows[2]                       # ("species", 1, "Alpha")
    assert lay.panel_hit(_ENTRIES, rx + 1, ry + 1) == ("species", 1)
    (_t, (tx, ty, tw, th)) = rows[0]                       # un título: no clicable
    assert lay.panel_hit(_ENTRIES, tx + 1, ty + 1) is None
    assert lay.panel_hit(_ENTRIES, 0, 0) is None


def test_panel_buttons_por_fase():
    lay = L(5, 7)
    assert [b[0] for b in lay.panel_buttons("preparation")] == ["play"]
    run = lay.panel_buttons("running")
    assert [b[0] for b in run] == ["pause", "step", "speed:1", "speed:2", "speed:4", "restart"]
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


def test_inspector_rect_dentro_del_panel():
    from app.layout import Layout
    layout = Layout(10, 10, panel=260)
    x, y, w, h = layout.inspector_rect()
    assert x >= layout.grid_pixels_width and w > 0 and h > 0


def test_log_rect_baja_cuando_se_inspecciona():
    from app.layout import Layout
    layout = Layout(10, 10, panel=260)
    sin = layout.log_rect("running", inspecting=False)
    con = layout.log_rect("running", inspecting=True)
    assert con[1] > sin[1]                   # el log arranca mas abajo al inspeccionar


def test_center_on_cell_mueve_la_camara():
    from app.layout import Layout
    layout = Layout(20, 20, panel=260)
    layout.camera.zoom = 2.0                 # acercado: el mapa no cabe entero, el pan puede moverse
    layout.center_on_cell(0, 0)
    p1 = (layout.camera.pan_x, layout.camera.pan_y)
    layout.center_on_cell(19, 19)            # esquina opuesta
    p2 = (layout.camera.pan_x, layout.camera.pan_y)
    assert p1 != p2
