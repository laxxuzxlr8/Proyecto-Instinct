from app.camera import Camera


def test_world_screen_son_inversas():
    cam = Camera(800, 600)
    cam.fit(2000, 1500)
    sx, sy = cam.world_to_screen(1000, 750)
    ix, iy = cam.screen_to_world(sx, sy)
    assert abs(ix - 1000) < 1e-6 and abs(iy - 750) < 1e-6


def test_zoom_at_mantiene_fijo_el_punto_bajo_el_cursor():
    cam = Camera(800, 600)
    cam.fit(4000, 3000)                 # mapa grande: el clamp no interfiere en el centro
    sx, sy = 400, 300                   # cursor en el centro
    antes = cam.screen_to_world(sx, sy)
    cam.zoom_at(sx, sy, +1)             # acercar
    despues = cam.screen_to_world(sx, sy)
    assert abs(antes[0] - despues[0]) < 1e-6 and abs(antes[1] - despues[1]) < 1e-6


def test_zoom_se_topa_en_min_y_max():
    cam = Camera(800, 600); cam.fit(4000, 3000)
    for _ in range(50):
        cam.zoom_at(400, 300, +1)
    assert cam.zoom <= Camera.MAX_ZOOM + 1e-9
    for _ in range(100):
        cam.zoom_at(400, 300, -1)
    assert cam.zoom >= Camera.MIN_ZOOM - 1e-9


def test_pan_limitado_no_pierde_el_mapa():
    cam = Camera(800, 600); cam.fit(4000, 3000)
    for _ in range(100):
        cam.pan_by(-500, 0)            # empuja fuerte hacia un lado
    izq_visible, _ = cam.screen_to_world(0, 0)
    assert izq_visible >= -Camera.MARGIN / cam.zoom - 1e-6


def test_fit_encuadra_el_mapa_centrado():
    cam = Camera(800, 600); cam.fit(2000, 1000)
    for (ix, iy) in [(0, 0), (2000, 0), (0, 1000), (2000, 1000)]:
        sx, sy = cam.world_to_screen(ix, iy)
        assert -Camera.MARGIN - 1 <= sx <= 800 + Camera.MARGIN + 1
        assert -Camera.MARGIN - 1 <= sy <= 600 + Camera.MARGIN + 1


def test_center_on_deja_el_punto_en_el_centro():
    cam = Camera(1000, 720)
    cam.fit(5000, 5000)                      # mapa grande: el clamp no estorba en el centro
    cam.center_on(2500, 2500)
    sx, sy = cam.world_to_screen(2500, 2500)
    assert abs(sx - 500) < 1 and abs(sy - 360) < 1
