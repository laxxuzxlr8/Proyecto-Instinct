from app.theme import noise_heat_color
from runtime.noise import SHOOT_LOUDNESS


def test_devuelve_rgba_de_cuatro_canales():
    color = noise_heat_color(5)
    assert len(color) == 4
    assert all(0 <= c <= 255 for c in color)


def test_nivel_maximo_es_rojo_opaco():
    r, g, b, a = noise_heat_color(SHOOT_LOUDNESS)
    assert r > 180 and g < 100 and b < 100      # rojo
    assert a == 150                             # alfa maximo del rango


def test_nivel_minimo_es_frio_y_translucido():
    r, g, b, a = noise_heat_color(0)
    assert b > r                                # tono frio (azulado)
    assert a == 70                              # alfa minimo del rango


def test_el_alfa_crece_con_la_intensidad():
    bajo = noise_heat_color(2)[3]
    alto = noise_heat_color(12)[3]
    assert bajo < alto


def test_por_encima_de_la_referencia_satura_sin_pasarse():
    assert noise_heat_color(999) == noise_heat_color(SHOOT_LOUDNESS)
