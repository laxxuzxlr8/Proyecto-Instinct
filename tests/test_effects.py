from app.effects import EffectsAnimator
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature
from language.compiler import compile_creature

SRC_A = ("creature Alfa\nfaction isengard\nhealth 80\nvision 4\nlifespan 400\n"
         "start:\nwait(1)\ngoto start\n")
SRC_B = ("creature Beta\nfaction mordor\nhealth 80\nvision 4\nlifespan 400\n"
         "start:\nwait(1)\ngoto start\n")


def grass():
    return Terrain("Grass", ".", 100, 2)


def _world():
    return World(Grid(3, 3, grass))


def _kinds(anim):
    return [k for (k, *_rest) in anim.overlays()]


def test_lunge_offset_apunta_al_objetivo_y_decae():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.fx_prev = [("lunge", 1, 1, 2, 1)]        # empuje hacia el este (dx=1, dy=0)
    anim.end_tick(world)
    assert anim.lunge_offset_of(c) == (0.0, 0.0)   # en age 0 el offset es nulo...
    anim.advance(EffectsAnimator.LUNGE_MS // 2)
    ox, oy = anim.lunge_offset_of(c)
    assert ox > 0 and oy == 0                      # ...pico hacia el este a media duración
    anim.advance(EffectsAnimator.LUNGE_MS)         # pasada la duración, se purga
    assert anim.lunge_offset_of(c) == (0.0, 0.0)


def test_sin_lunge_el_offset_es_cero():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    assert anim.lunge_offset_of(c) == (0.0, 0.0)


def test_tracer_se_registra_desde_fx_y_se_desvanece():
    world = _world()
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.fx_prev = [("tracer", 0, 0, 2, 2)]
    anim.end_tick(world)
    assert anim.tracers() == [(0, 0, 2, 2, 0.0)]
    anim.advance(EffectsAnimator.TRACER_MS)        # expira
    assert anim.tracers() == []


def test_anillo_de_rugido_desde_el_buffer_de_sonidos():
    world = _world()
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.sounds_prev = [(1, 1, 8, "auxilio", "roar")]
    anim.end_tick(world)
    assert "roar" in _kinds(anim)


def test_objeto_que_pierde_reserva_se_tine_de_rojo():
    world = _world()
    obj = Object("Supplies", "$", 30)
    world.grid.cell_at(1, 1).occupant = obj
    anim = EffectsAnimator()
    anim.begin_tick(world)
    obj.damage(5)                       # lo atacan/consumen: baja la reserva
    anim.end_tick(world)
    tint = anim.tint_of(obj)
    assert tint is not None
    assert tint[0] > tint[1] and tint[0] > tint[2]    # rojo dominante


def test_objeto_sin_cambio_de_reserva_no_se_tine():
    world = _world()
    obj = Object("Rock", "#", 100)
    world.grid.cell_at(1, 1).occupant = obj
    anim = EffectsAnimator()
    anim.begin_tick(world)
    anim.end_tick(world)                # nadie lo tocó
    assert anim.tint_of(obj) is None


def test_objeto_que_desaparece_dispara_cue_de_destruccion():
    world = _world()
    world.grid.cell_at(0, 0).occupant = Object("Barricade", "=", 10)
    anim = EffectsAnimator()
    anim.begin_tick(world)                 # foto con la barricada
    world.grid.remove(0, 0)                # la derriban durante el tick
    anim.end_tick(world)
    overlays = [(k, x, y) for (k, x, y, _p) in anim.overlays()]
    assert ("destroy", 0, 0) in overlays


def test_corpse_que_desaparece_no_dispara_destruccion():
    from world.entities import Corpse
    especie = compile_creature(
        "creature Z\nfaction f\nhealth 10\nvision 3\nlifespan 100\nstart:\nwait(1)\n")
    world = _world()
    world.grid.cell_at(0, 0).occupant = Corpse(especie)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.grid.remove(0, 0)                # el cadáver reanima (desaparece)
    anim.end_tick(world)
    assert "destroy" not in _kinds(anim)


def test_muerte_genera_overlay_en_la_casilla_previa():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 2, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.remove_creature(c)                       # murió (remove borra su x,y)
    anim.end_tick(world)
    muerte = next(o for o in anim.overlays() if o[0] == "death")
    assert (muerte[1], muerte[2]) == (2, 1)        # en su casilla previa (de la foto)


def test_nacimiento_genera_overlay():
    world = _world()
    a = Creature(compile_creature(SRC_A)); world.add_creature(a, 0, 0)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.add_creature(Creature(compile_creature(SRC_A)), 1, 1)   # nace
    anim.end_tick(world)
    nac = next(o for o in anim.overlays() if o[0] == "birth")
    assert (nac[1], nac[2]) == (1, 1)


def test_conversion_genera_overlay():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    otra = compile_creature(SRC_B)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    c.species = otra                               # cambió de especie (conversión)
    anim.end_tick(world)
    assert "convert" in _kinds(anim)


def test_poof_al_aparecer_un_objeto():
    world = _world()
    anim = EffectsAnimator()
    anim.begin_tick(world)
    world.grid.cell_at(2, 2).occupant = Object("Barricade", "=", 20)   # objeto nuevo
    anim.end_tick(world)
    poof = next(o for o in anim.overlays() if o[0] == "poof")
    assert (poof[1], poof[2]) == (2, 2)


def test_objeto_de_siempre_no_hace_poof():
    world = _world()
    world.grid.cell_at(0, 0).occupant = Object("Rock", "#", 100)    # ya estaba
    anim = EffectsAnimator()
    anim.begin_tick(world)
    anim.end_tick(world)                            # sin cambios
    assert "poof" not in _kinds(anim)


def test_advance_envejece_y_caduca():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 0, 0)
    anim = EffectsAnimator()
    anim.begin_tick(world); world.remove_creature(c); anim.end_tick(world)
    p0 = anim.overlays()[0][3]
    anim.advance(EffectsAnimator.DEATH_MS // 2)
    assert anim.overlays()[0][3] > p0               # progresó
    anim.advance(EffectsAnimator.DEATH_MS)          # supera la duración
    assert anim.overlays() == []                    # caducó


def test_tinte_de_dano_cuando_la_caida_supera_la_edad():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    c.health -= 10                                  # daño real (más que el -1 de edad)
    anim.end_tick(world)
    tint = anim.tint_of(c)
    assert tint is not None and tint[:3] == EffectsAnimator.DAMAGE_COLOR


def test_el_desgaste_de_edad_solo_no_tinta():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    c.health -= 1                                   # solo el desgaste de edad
    anim.end_tick(world)
    assert anim.tint_of(c) is None


def test_tinte_de_cura_con_ganancia_neta():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    c.health += 5                                   # curó
    anim.end_tick(world)
    tint = anim.tint_of(c)
    assert tint is not None and tint[:3] == EffectsAnimator.HEAL_COLOR


def test_la_conversion_suprime_el_tinte_de_dano():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    otra = compile_creature(SRC_B)
    anim = EffectsAnimator()
    anim.begin_tick(world)
    c.species = otra; c.health -= 50                # conversión (convert_to baja salud a 1)
    anim.end_tick(world)
    assert anim.tint_of(c) is None                  # manda la conversión, no el daño
    assert "convert" in _kinds(anim)


def test_tinte_caduca_y_se_desvanece():
    world = _world()
    c = Creature(compile_creature(SRC_A)); world.add_creature(c, 1, 1)
    anim = EffectsAnimator()
    anim.begin_tick(world); c.health -= 10; anim.end_tick(world)
    a0 = anim.tint_of(c)[3]
    anim.advance(EffectsAnimator.DAMAGE_MS // 2)
    assert anim.tint_of(c)[3] < a0                  # el alfa baja (se desvanece)
    anim.advance(EffectsAnimator.DAMAGE_MS)
    assert anim.tint_of(c) is None                  # caducó
