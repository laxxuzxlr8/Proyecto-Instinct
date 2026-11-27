from runtime.noise import noise_field


def test_una_fuente_decae_una_casilla_por_distancia():
    # loudness 5 en (10, 10): la casilla fuente vale 5 y baja 1 por anillo Chebyshev.
    campo = noise_field([(10, 10, 5, "", "roar")], width=40, height=40)
    assert campo[(10, 10)] == 5
    assert campo[(11, 10)] == 4        # dist 1
    assert campo[(14, 10)] == 1        # dist 4 (ultimo audible)
    assert (15, 10) not in campo       # dist 5: nivel 0, no aparece
    assert campo[(12, 12)] == 3        # Chebyshev: dist 2 en diagonal


def test_dos_fuentes_se_quedan_con_el_maximo_no_la_suma():
    # Dos fuentes que se solapan en (10, 10): max(5-0, 3-3) = 5, no 5+0.
    campo = noise_field([(10, 10, 5, "", "roar"), (13, 10, 3, "", "roar")],
                        width=40, height=40)
    assert campo[(10, 10)] == 5
    assert campo[(13, 10)] == 3        # su propia fuente domina aqui
    assert campo[(11, 10)] == 4        # 5-1 gana a 3-2


def test_silencio_devuelve_dict_vacio():
    assert noise_field([], width=40, height=40) == {}


def test_acotado_al_tablero_sin_coordenadas_fuera():
    # Fuente en la esquina: no debe generar casillas negativas ni fuera de rango.
    campo = noise_field([(0, 0, 5, "", "roar")], width=40, height=40)
    assert all(0 <= x < 40 and 0 <= y < 40 for (x, y) in campo)
    assert campo[(0, 0)] == 5
