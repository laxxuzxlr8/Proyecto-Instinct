"""Comportamiento de los 4 fireflies: economía, cría, aviso y muralla."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature, Refugio, Barricade, Corpse, apply_spores
from language.compiler import compile_creature
from runtime.turn_context import TurnContext
from runtime.interpreter import run_turn
from runtime.simulation import Simulation


def mundo_grass(w, h):
    grid = Grid(w, h, lambda: Terrain("Grass", ".", 100, 2))
    return World(grid, seed=0)


def cargar(nombre):
    with open(f"creatures/{nombre}.ins", encoding="utf-8") as f:
        return compile_creature(f.read())


def enemigo(world, x, y, faction="cordyceps", infected=1, health=100):
    sp = compile_creature(
        f"creature Dummy\nfaction {faction}\nhealth {health}\nvision 3\n"
        f"lifespan 999\ninfected {infected}\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    c.health = health
    return c


def turno(species, c, world):
    run_turn(species.program, c, TurnContext(c, world))


# ---------------- Esquiva de esporas (los 8 humanos) ----------------

def test_humano_esquiva_la_casilla_contaminada_al_moverse():
    world = mundo_grass(5, 5)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 1, 1)
    apply_spores(world.grid.terrain_at(2, 2))     # destino diagonal, contaminado
    c.variables["mx"] = 1
    c.variables["my"] = 1
    c.variables["spd"] = 1
    c.pc = bld.program.labels["approach"]          # fuerza el idioma de movimiento
    turno(bld, c, world)
    assert (c.x, c.y) == (2, 1)                     # rodeó por un eje a casilla limpia
    assert world.grid.terrain_at(c.x, c.y).spores is None


def test_humano_sale_de_las_esporas_si_esta_dentro():
    world = mundo_grass(3, 1)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 1, 0)
    apply_spores(world.grid.terrain_at(1, 0))      # está sobre esporas
    turno(sol, c, world)
    assert (c.x, c.y) != (1, 0)                     # dio un paso para salir
    assert world.grid.terrain_at(c.x, c.y).spores is None


def _hay_barricada(world, x, y):
    return isinstance(world.grid.occupant_at(x, y), Barricade)


def _cuenta_barricadas(world):
    return sum(1 for yy in range(world.grid.height) for xx in range(world.grid.width)
               if isinstance(world.grid.occupant_at(xx, yy), Barricade))


def test_builder_levanta_el_muro_a_distancia_dejando_foso():
    world = mundo_grass(11, 11)
    world.grid.cell_at(5, 5).occupant = Refugio()
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 5, 8)                 # home_dist 3; casilla objetivo (5,9) par -> construye
    turno(bld, c, world)
    assert _hay_barricada(world, 5, 9)          # muro en el anillo (distancia 4)
    # el foso (distancias 1-2 del Refugio) queda despejado
    for yy in range(4, 7):
        for xx in range(4, 7):
            assert not _hay_barricada(world, xx, yy)


def test_builder_deja_hueco_en_casilla_impar():
    world = mundo_grass(11, 11)
    world.grid.cell_at(5, 5).occupant = Refugio()
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 7, 8)                 # home_dist 3; objetivo (8,9) impar -> hueco (no construye)
    turno(bld, c, world)
    assert _cuenta_barricadas(world) == 0


def test_soldier_remata_cadaver_adyacente():
    world = mundo_grass(3, 1)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 0, 0)
    corpse = Corpse(sol)
    world.grid.cell_at(1, 0).occupant = corpse
    turno(sol, c, world)
    assert corpse.reserve < 20                   # lo golpea para que no reanime


# ---------------- Scavenger ----------------

def test_scavenger_cosecha_supplies_adyacente_y_se_cura():
    world = mundo_grass(4, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 0, 0)
    supplies = Object("Supplies", "$", 100)
    world.grid.cell_at(1, 0).occupant = supplies
    turno(sca, c, world)
    assert supplies.reserve == 100 - 15     # consume(supply_dx,supply_dy,15,15)
    assert c.health == 70 + 15


def test_scavenger_no_ataca_las_rocas():
    world = mundo_grass(4, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 0, 0)
    roca = Object("Rock", "#", 100)
    world.grid.cell_at(1, 0).occupant = roca   # solo una roca, ningún Supplies
    turno(sca, c, world)
    assert roca.reserve == 100               # no la tocó (el bug viejo la picaba)


def test_scavenger_deposita_su_excedente_en_el_refugio():
    world = mundo_grass(3, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 0, 0)
    c.health = 100                           # 30 de excedente sobre su base (70)
    refugio = Refugio()
    refugio.reserve = 10                      # con margen bajo el tope (80) para que entren los +60
    world.grid.cell_at(1, 0).occupant = refugio
    r0 = refugio.reserve
    turno(sca, c, world)
    assert refugio.reserve == r0 + 60        # stock 1:2 de 30
    assert c.health == 70                    # se quedó en su vida base


def test_soldier_aparca_y_duerme_al_curarse_en_casa():
    world = mundo_grass(5, 5)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 2, 2)
    c.health = 20                                   # crítico
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(2, 1).occupant = refu        # casa adyacente (home_dist 1)
    turno(sol, c, world)
    assert c.asleep_turns > 0                        # durmió de verdad (antes wait(1) dejaba 0)
    assert (c.x, c.y) == (2, 2)                      # no orbita: se queda quieto


def test_soldier_huye_hacia_la_base():
    world = mundo_grass(9, 9)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 4, 4)
    c.health = 90
    refu = Refugio(resource_max=300)
    world.grid.cell_at(4, 0).occupant = refu         # casa al norte
    enemigo(world, 6, 4, faction="hunters", infected=0)   # enemigo al este
    c.pc = sol.program.labels["flee"]
    turno(sol, c, world)
    assert c.y < 4                                   # huyó hacia casa (norte); la huida ciega iría al oeste


def test_firefly_no_cria_sin_provisiones():
    world = mundo_grass(5, 5)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 2, 2)
    c.health = 90
    refu = Refugio(resource_max=300)
    refu.reserve = 60                                # en el suelo: sin provisiones
    world.grid.cell_at(2, 1).occupant = refu
    before = len(world.creatures)
    for _ in range(12):
        c.pc = sol.program.labels["maybe_breed"]
        turno(sol, c, world)
    assert len(world.creatures) == before            # no crió (home_reserve < 120)


def test_firefly_cria_con_provisiones_de_sobra():
    world = mundo_grass(5, 5)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 2, 2)
    c.health = 90
    refu = Refugio(resource_max=300)
    refu.reserve = 300                               # provisiones de sobra
    world.grid.cell_at(2, 1).occupant = refu
    before = len(world.creatures)
    nacio = False
    for _ in range(60):                              # con cadencia 1/4, en 60 intentos nace
        c.pc = sol.program.labels["maybe_breed"]
        turno(sol, c, world)
        if len(world.creatures) > before:
            nacio = True
            break
    assert nacio


def test_builder_construye_a_distancia_hacia_afuera():
    world = mundo_grass(11, 5)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 3, 2)                       # home_dist 3 del refugio en (0,2)
    c.health = 90
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(0, 2).occupant = refu
    c.pc = bld.program.labels["wall_routine"]
    turno(bld, c, world)
    assert _hay_barricada(world, 4, 2)               # construyó hacia afuera (x - home_dx = 3+1)


def test_builder_patrulla_si_no_puede_construir_aqui():
    from world.entities import Barricade
    world = mundo_grass(11, 5)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 3, 2)
    c.health = 90
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(0, 2).occupant = refu
    world.grid.cell_at(4, 2).occupant = Barricade(15)   # el hueco hacia afuera ya está ocupado
    c.pc = bld.program.labels["wall_routine"]
    before = (c.x, c.y)
    turno(bld, c, world)
    assert (c.x, c.y) != before                        # rodeó (tangencial), no se quedó oscilando


def test_scout_aparca_y_duerme_al_curarse_en_casa():
    world = mundo_grass(5, 5)
    sct = cargar("scout")
    c = Creature(sct)
    world.add_creature(c, 2, 2)
    c.health = 15
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(2, 1).occupant = refu
    turno(sct, c, world)
    assert c.asleep_turns > 0
    assert (c.x, c.y) == (2, 2)


def test_scavenger_explora_hacia_afuera_sin_supplies_a_la_vista():
    world = mundo_grass(9, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 4, 0)
    c.health = 65                                    # sano, sin excedente
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(1, 0).occupant = refu         # casa al oeste
    turno(sca, c, world)
    assert c.x > 4                                   # se alejó de casa a buscar (antes driftaba)


def test_scavenger_deposita_excedente_junto_a_casa():
    world = mundo_grass(5, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 2, 0)
    c.health = 100                                   # excedente 30 sobre su base (70)
    refu = Refugio(resource_max=300)
    refu.reserve = 100
    world.grid.cell_at(1, 0).occupant = refu
    turno(sca, c, world)
    assert refu.reserve > 100                         # depositó (stock 1:2)
    assert c.health < 100                             # pagó el excedente


def test_scavenger_huye_del_enemigo():
    world = mundo_grass(5, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 2, 0)
    enemigo(world, 4, 0)                      # enemigo al este
    turno(sca, c, world)
    assert c.x < 2                           # retrocedió hacia el oeste


# ---------------- Soldier ----------------

def test_soldier_pelea_al_rival_humano_adyacente():
    world = mundo_grass(3, 1)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 0, 0)
    rival = enemigo(world, 1, 0, faction="hunters", infected=0)
    turno(sol, c, world)
    assert rival.health == 100 - 18          # attack(enemy_dx, enemy_dy, 18)


def test_soldier_retrocede_del_infectado_si_esta_debil():
    world = mundo_grass(3, 1)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 1, 0)
    c.health = 35                            # débil pero no crítico (>25)
    inf = enemigo(world, 2, 0, faction="cordyceps", infected=1)
    turno(sol, c, world)
    assert inf.health == 100                 # no atacó al infectado
    assert c.x == 0                          # retrocedió al oeste


def test_soldier_cria_en_el_refugio_con_provisiones():
    world = mundo_grass(5, 5)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 2, 2)
    refu = Refugio(resource_max=300)
    refu.reserve = 300                              # provisiones de sobra
    world.grid.cell_at(2, 1).occupant = refu
    assert _cria_forzando(sol, c, world)            # reclutó un soldado


def test_soldier_mordido_no_cria():
    world = mundo_grass(5, 5)
    sol = cargar("soldier")
    c = Creature(sol)
    world.add_creature(c, 2, 2)
    refu = Refugio(resource_max=300)
    refu.reserve = 300                       # con provisiones: lo único que debe frenar es la mordida
    world.grid.cell_at(2, 1).occupant = refu
    c.bite_timer = 3                         # está mordido (incubando)
    assert not _cria_forzando(sol, c, world)  # no cría mientras incuba, pese a las provisiones


# ---------------- Scout ----------------

def test_scout_ruge_al_ver_enemigo():
    world = mundo_grass(6, 1)
    scout = cargar("scout")
    c = Creature(scout)
    world.add_creature(c, 0, 0)
    enemigo(world, 4, 0)
    turno(scout, c, world)
    assert any(kind == "roar" for (_, _, _, _, kind) in world.sounds_current)


def test_scout_no_cria():
    world = mundo_grass(7, 7)
    scout = cargar("scout")
    c = Creature(scout)
    world.add_creature(c, 3, 3)             # solo, sin enemigos
    sim = Simulation(world)
    for _ in range(8):
        sim.run_tick()
    assert len(world.creatures) == 1        # el viejo reclutaba; el nuevo no


def test_firefly_oye_alarma_y_va_al_refugio():
    world = mundo_grass(4, 1)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 0, 0)
    world.grid.cell_at(3, 0).occupant = Refugio()   # casa al este
    world.emit_sound(1, 0, 8, "", "roar")           # rugido de alarma cercano
    world.swap_sounds()
    turno(sca, c, world)
    assert c.x == 2                          # se replegó hacia el Refugio (rally vel 2)


# ---------------- Builder ----------------

def test_builder_pica_material_de_una_roca():
    world = mundo_grass(4, 1)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 0, 0)
    roca = Object("Rock", "#", 100)
    world.grid.cell_at(1, 0).occupant = roca
    turno(bld, c, world)
    assert roca.reserve == 100 - 10          # consume(object_dx, object_dy, 10, 10)


def _aliados_lejanos(world, n, faction="fireflies"):
    """Puebla n aliados pasivos (cuentan para total_allies) en una fila lejana."""
    for i in range(n):
        enemigo(world, 8 - i, 8, faction=faction, infected=0)


def test_builder_con_colonia_llena_no_cria_y_va_a_amurallar():
    world = mundo_grass(9, 9)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 1, 1)
    world.grid.terrain_at(1, 1).shelter_projected = True   # está en refugio (in_shelter)
    world.grid.cell_at(0, 0).occupant = Refugio()     # casa en diagonal (home_dist 1)
    _aliados_lejanos(world, 4)                         # total_allies >= 4 -> no cría, amuralla
    antes = len(world.creatures)
    turno(bld, c, world)
    assert len(world.creatures) == antes               # no reclutó (colonia llena -> a la muralla)


def _cria_forzando(species, c, world, n=60):
    """Fuerza la rama maybe_breed varios turnos (tolera la cadencia random%4) y
    dice si nació alguien. Fuerza el pc cada turno para que la deriva de una
    cadencia fallida no saque a la criatura del refugio del escenario."""
    antes = len(world.creatures)
    for _ in range(n):
        c.pc = species.program.labels["maybe_breed"]
        turno(species, c, world)
        if len(world.creatures) > antes:
            return True
    return False


def test_scavenger_cria_en_el_refugio_con_provisiones():
    world = mundo_grass(5, 5)
    sca = cargar("scavenger")
    c = Creature(sca)
    world.add_creature(c, 2, 2)
    c.health = 70
    refu = Refugio(resource_max=300)
    refu.reserve = 300                               # provisiones de sobra (home_reserve > 120)
    world.grid.cell_at(2, 1).occupant = refu
    assert _cria_forzando(sca, c, world)             # reclutó un Scavenger


def test_scout_cria_en_el_refugio_con_provisiones():
    world = mundo_grass(5, 5)
    scout = cargar("scout")
    c = Creature(scout)
    world.add_creature(c, 2, 2)
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(2, 1).occupant = refu
    assert _cria_forzando(scout, c, world)


def test_builder_cria_si_la_colonia_es_pequena():
    world = mundo_grass(5, 5)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 2, 2)
    refu = Refugio(resource_max=300)
    refu.reserve = 300
    world.grid.cell_at(2, 1).occupant = refu
    assert _cria_forzando(bld, c, world)             # colonia pequeña + provisiones -> recluta


def test_builder_huye_y_no_pelea():
    world = mundo_grass(4, 1)
    bld = cargar("builder")
    c = Creature(bld)
    world.add_creature(c, 2, 0)
    inf = enemigo(world, 3, 0, faction="cordyceps", infected=1)
    turno(bld, c, world)
    assert inf.health == 100                 # nunca ataca
    assert c.x < 2                           # huye al oeste


# ---------------- Humo conjunto ----------------

def test_fireflies_corrida_larga_sin_errores():
    world = mundo_grass(9, 9)
    world.grid.cell_at(4, 4).occupant = Refugio()   # proyecta cobijo a sus vecinas cada tick
    world.grid.cell_at(6, 4).occupant = Object("Supplies", "$", 100)
    world.grid.cell_at(2, 2).occupant = Object("Rock", "#", 100)
    for nombre, (sx, sy) in [("soldier", (3, 4)), ("scavenger", (5, 4)),
                             ("scout", (4, 3)), ("builder", (4, 5))]:
        world.add_creature(Creature(cargar(nombre)), sx, sy)
    enemigo(world, 8, 8, faction="cordyceps", infected=1)
    sim = Simulation(world)
    for _ in range(40):
        sim.run_tick()
    assert world.errors == []               # ningún instinto reventó


def test_economia_refugio_ciclo_completo_sin_errores():
    world = mundo_grass(9, 9)
    refugio = Refugio(); refugio.reserve = 120
    world.grid.cell_at(4, 4).occupant = refugio
    world.grid.cell_at(6, 4).occupant = Object("Supplies", "$", 100)
    for nombre, (sx, sy) in [("soldier", (3, 4)), ("scavenger", (5, 4)),
                             ("scout", (4, 3)), ("builder", (4, 5))]:
        c = Creature(cargar(nombre))
        c.health = c.health - 15                      # algo heridos: el refugio tendrá que curar
        world.add_creature(c, sx, sy)
    sim = Simulation(world)
    for _ in range(40):
        sim.run_tick()
    assert world.errors == []                         # ningún instinto reventó
    assert refugio.reserve >= Refugio.BASE_LIFE       # la cura nunca lo llevó por debajo del suelo


# ---------------- Soldier armado (dispara + melee + rearme) ----------------

def test_soldier_dispara_a_distancia_si_tiene_ammo():
    world = mundo_grass(9, 1)
    sp = cargar("soldier")
    c = Creature(sp); world.add_creature(c, 0, 0)
    enemigo(world, 4, 0, faction="hunters", infected=0)   # rival humano a distancia 4
    turno(sp, c, world)
    assert c.last_action is not None and c.last_action.name == "shoot"
    assert c.ammo == 3                                     # gastó una bala


def test_soldier_melee_de_cerca():
    world = mundo_grass(9, 1)
    sp = cargar("soldier")
    c = Creature(sp); world.add_creature(c, 0, 0)
    enemigo(world, 1, 0, faction="hunters", infected=0)   # rival adyacente
    turno(sp, c, world)
    assert c.last_action.name == "attack"


def test_soldier_se_rearma_en_el_refugio():
    world = mundo_grass(5, 5)
    world.grid.cell_at(2, 2).occupant = Refugio()
    world.project_object_fields()
    sp = cargar("soldier")
    c = Creature(sp); c.ammo = 0
    world.add_creature(c, 2, 1)                            # adyacente al Refugio, cobijado
    turno(sp, c, world)
    assert c.last_action.name == "reload" and c.ammo == 4
