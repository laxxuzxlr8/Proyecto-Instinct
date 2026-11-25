from app.animation import MovementAnimator


class FakeCreature:
    """Doble mínimo: el animator solo mira x, y."""
    def __init__(self, x, y):
        self.x = x
        self.y = y


def test_begin_end_arma_transicion():
    c = FakeCreature(2, 3)
    anim = MovementAnimator()
    anim.begin_tick([c])
    c.x, c.y = 3, 3                         # el tick lo movió
    anim.end_tick([c])
    assert anim.transitions[c] == (2, 3, 3, 3)


def test_pos_interpola_en_alpha():
    c = FakeCreature(0, 0)
    anim = MovementAnimator()
    anim.begin_tick([c]); c.x, c.y = 4, 0; anim.end_tick([c])
    assert anim.pos_of(c) == (0.0, 0.0)                 # alpha 0 (reloj recién reiniciado)
    anim.advance(MovementAnimator.SLIDE_MS // 2)
    assert anim.pos_of(c) == (2.0, 0.0)                 # medio camino
    anim.advance(MovementAnimator.SLIDE_MS)             # tapa en SLIDE_MS
    assert anim.pos_of(c) == (4.0, 0.0)                 # destino


def test_nacida_no_se_desliza():
    madre = FakeCreature(0, 0)
    anim = MovementAnimator()
    anim.begin_tick([madre])                            # la cría no existía en la foto
    cria = FakeCreature(1, 1)
    anim.end_tick([madre, cria])
    assert anim.transitions[cria] == (1, 1, 1, 1)       # desde == hasta: aparece en su casilla


def test_muerta_no_tiene_transicion():
    a = FakeCreature(0, 0); b = FakeCreature(1, 0)
    anim = MovementAnimator()
    anim.begin_tick([a, b])
    anim.end_tick([a])                                  # b murió
    assert a in anim.transitions and b not in anim.transitions


def test_pos_de_desconocida_es_none():
    anim = MovementAnimator()
    assert anim.pos_of(FakeCreature(0, 0)) is None


def test_clock_tapa_en_slide_ms():
    anim = MovementAnimator()
    anim.clock_ms = 0
    anim.advance(10_000)
    assert anim.clock_ms == MovementAnimator.SLIDE_MS
    assert anim.alpha == 1.0


def test_catch_up_se_queda_el_ultimo_tick():
    c = FakeCreature(0, 0)
    anim = MovementAnimator()
    anim.begin_tick([c]); c.x = 1; anim.end_tick([c])
    anim.begin_tick([c]); c.x = 2; anim.end_tick([c])
    assert anim.transitions[c] == (1, 0, 2, 0)          # solo el último salto
