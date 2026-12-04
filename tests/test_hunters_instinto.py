"""Comportamiento de los 4 hunters: cazar fireflies, evadir cordyceps, dilema del arma."""
from world.grid import Grid
from world.world import World
from world.entities import Terrain, Object, Creature, Trap, Corpse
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


def bicho(world, x, y, faction, infected=0, health=100, vision=3):
    sp = compile_creature(
        f"creature Dummy\nfaction {faction}\nhealth {health}\nvision {vision}\n"
        f"lifespan 999\ninfected {infected}\nstart:\nwait(1)\ngoto start\n")
    c = Creature(sp)
    world.add_creature(c, x, y)
    c.health = health
    return c


def turno(species, c, world):
    run_turn(species.program, c, TurnContext(c, world))


def _pon_cover(world, x, y):
    world.grid.cell_at(x, y).terrain = Terrain("Cover", '"', 100, 2, conceals=True)


def test_raider_se_repliega_hacia_el_cover():
    world = mundo_grass(9, 9)
    _pon_cover(world, 4, 1)                       # Cover al norte
    rai = cargar("raider")
    c = Creature(rai)
    world.add_creature(c, 4, 4)
    c.health = 90
    bicho(world, 6, 4, "cordyceps", infected=1)  # infectado al este -> evadir
    c.pc = rai.program.labels["back_off"]
    turno(rai, c, world)
    assert c.y < 4                                # fue al Cover (norte); la huida ciega iría al oeste


def test_baiter_en_crisis_se_cura_con_graze():
    world = mundo_grass(5, 5)
    bai = cargar("baiter")
    c = Creature(bai)
    world.add_creature(c, 2, 2)
    c.health = 18                                # en crisis, sin enemigos ni supplies
    turno(bai, c, world)
    assert c.health > 18                         # grazing lo cura (antes no tenía cómo curarse)


def test_baiter_escapa_hacia_el_cover():
    world = mundo_grass(9, 9)
    _pon_cover(world, 4, 1)
    bai = cargar("baiter")
    c = Creature(bai)
    world.add_creature(c, 4, 4)
    c.health = 40
    bicho(world, 5, 4, "cordyceps", infected=1)  # infectado adyacente al este
    c.pc = bai.program.labels["escape"]
    turno(bai, c, world)
    assert c.y < 4                                # escapó al Cover (norte)


def test_trapper_escapa_hacia_el_cover():
    world = mundo_grass(9, 9)
    _pon_cover(world, 4, 1)
    tra = cargar("trapper")
    c = Creature(tra)
    world.add_creature(c, 4, 4)
    c.health = 90
    bicho(world, 5, 4, "fireflies", infected=0)  # rival adyacente al este
    c.pc = tra.program.labels["escape"]
    turno(tra, c, world)
    assert c.y < 4


def test_ranger_se_reubica_hacia_el_cover():
    world = mundo_grass(9, 9)
    _pon_cover(world, 4, 1)                       # Cover al norte, sin sonido en el mundo
    rng = cargar("ranger")
    c = Creature(rng)
    world.add_creature(c, 4, 4)
    c.pc = rng.program.labels["reposition"]
    turno(rng, c, world)
    assert c.y < 4                                # se reubicó hacia el Cover (antes: drift)


# ---------------- Trapper (poner y retirarse) ----------------

def _cuenta_cepos(world):
    return sum(1 for yy in range(world.grid.height) for xx in range(world.grid.width)
               if isinstance(world.grid.occupant_at(xx, yy), Trap))


def test_trapper_pone_cepo_y_se_retira_sin_quedarse_clavado():
    world = mundo_grass(9, 9)
    tr = cargar("trapper")
    c = Creature(tr)
    world.add_creature(c, 4, 4)
    bicho(world, 4, 1, "fireflies", vision=1)   # enemigo a distancia 3, dentro de visión 4
    puestos = 0
    for _ in range(8):
        antes = _cuenta_cepos(world)
        turno(tr, c, world)
        if _cuenta_cepos(world) > antes:
            puestos += 1
    assert puestos >= 1                          # llegó a poner al menos un cepo
    assert (c.x, c.y) != (4, 4)                   # se retiró: no se quedó clavado (antes: hold eterno)


def test_raider_remata_cadaver_adyacente():
    world = mundo_grass(3, 1)
    rai = cargar("raider")
    c = Creature(rai)
    world.add_creature(c, 0, 0)
    corpse = Corpse(rai)
    world.grid.cell_at(1, 0).occupant = corpse
    turno(rai, c, world)
    assert corpse.reserve < 20                   # lo golpea para que no reanime


def test_raider_ataca_al_firefly_adyacente():
    world = mundo_grass(3, 1)
    raider = cargar("raider")
    c = Creature(raider)
    world.add_creature(c, 0, 0)
    ff = bicho(world, 1, 0, "fireflies")
    turno(raider, c, world)
    assert ff.health == 100 - 20             # attack(enemy_dx, enemy_dy, 20)


def test_raider_retrocede_del_infectado_adyacente():
    world = mundo_grass(3, 1)
    raider = cargar("raider")
    c = Creature(raider)
    world.add_creature(c, 1, 0)
    inf = bicho(world, 2, 0, "cordyceps", infected=1)
    turno(raider, c, world)
    assert inf.health == 100                 # no muerde-trade
    assert c.x == 0                          # retrocede (oeste)


def test_raider_evita_al_infectado_visible():
    world = mundo_grass(6, 1)
    raider = cargar("raider")
    c = Creature(raider)
    world.add_creature(c, 2, 0)
    bicho(world, 4, 0, "cordyceps", infected=1)   # infectado al este, no adyacente
    turno(raider, c, world)
    assert c.x < 2                           # se aleja del infectado


def test_raider_carga_al_firefly_visible():
    world = mundo_grass(6, 1)
    raider = cargar("raider")
    c = Creature(raider)
    world.add_creature(c, 0, 0)
    bicho(world, 4, 0, "fireflies")          # firefly al este
    turno(raider, c, world)
    assert c.x == 2                          # carga vel 2 hacia el firefly


# ---------------- Ranger ----------------

def test_ranger_dispara_al_firefly_a_distancia():
    world = mundo_grass(6, 1)
    ranger = cargar("ranger")
    c = Creature(ranger)
    world.add_creature(c, 0, 0)
    ff = bicho(world, 3, 0, "fireflies")
    turno(ranger, c, world)
    assert ff.health == 100 - 25             # shoot(enemy_dx, enemy_dy, 25)
    assert c.ammo == 6 - 1                    # gastó una bala


def test_ranger_sin_balas_y_acorralado_usa_el_cuchillo():
    world = mundo_grass(3, 1)
    ranger = cargar("ranger")
    c = Creature(ranger)
    world.add_creature(c, 0, 0)
    c.ammo = 0
    ff = bicho(world, 1, 0, "fireflies")     # adyacente
    turno(ranger, c, world)
    assert ff.health == 100 - 12             # melee de emergencia (no se congela)


def test_ranger_kitea_al_enemigo_pegado_con_balas():
    world = mundo_grass(4, 1)
    ranger = cargar("ranger")
    c = Creature(ranger)
    world.add_creature(c, 2, 0)
    bicho(world, 3, 0, "fireflies")          # adyacente al este
    turno(ranger, c, world)
    assert c.x < 2                           # retrocede para recuperar distancia


# ---------------- Baiter ----------------

def _roars(world):
    return [s for s in world.sounds_current if s[4] == "roar"]


def test_baiter_arrastra_la_horda_acercandose_al_firefly():
    world = mundo_grass(7, 1)
    baiter = cargar("baiter")
    c = Creature(baiter)
    world.add_creature(c, 0, 0)
    bicho(world, 5, 0, "fireflies")           # firefly al este, dentro de visión (5)
    for _ in range(8):
        turno(baiter, c, world)
        world.swap_sounds()
    assert c.x > 0                            # se deslizó hacia el firefly (el viejo se quedaba quieto rugiendo)


def test_baiter_ruge_con_cadencia_no_cada_turno():
    world = mundo_grass(9, 9)                  # campo abierto, sin enemigos: ronda rugiendo
    baiter = cargar("baiter")
    c = Creature(baiter)
    world.add_creature(c, 4, 4)
    rugidos = 0
    turnos = 12
    for _ in range(turnos):
        turno(baiter, c, world)
        if _roars(world):
            rugidos += 1
        world.swap_sounds()
    assert 0 < rugidos < turnos               # rugió, pero NO en todos los turnos (el viejo rugía siempre)


def test_baiter_escapa_del_infectado_adyacente():
    world = mundo_grass(4, 1)
    baiter = cargar("baiter")
    c = Creature(baiter)
    world.add_creature(c, 2, 0)
    bicho(world, 3, 0, "cordyceps", infected=1)
    turno(baiter, c, world)
    assert c.x < 2                            # escapa del infectado


# ---------------- Trapper ----------------

def test_trapper_pone_cepo_hacia_el_enemigo():
    world = mundo_grass(8, 1)
    trapper = cargar("trapper")
    c = Creature(trapper)
    world.add_creature(c, 4, 0)
    bicho(world, 1, 0, "fireflies")          # enemigo al OESTE, a media distancia
    vistos = set()
    cepo_hacia_enemigo = False
    for _ in range(15):
        px = c.x                              # posición antes del turno
        turno(trapper, c, world)
        for x in range(8):
            occ = world.grid.cell_at(x, 0).occupant
            if isinstance(occ, Trap) and x not in vistos:
                vistos.add(x)
                if x < px:                    # lo puso hacia el enemigo (oeste), no al este
                    cepo_hacia_enemigo = True
    assert cepo_hacia_enemigo                 # dirigió el cepo al enemigo (el viejo lo ponía fijo al este)


def test_trapper_escapa_del_adyacente():
    world = mundo_grass(4, 1)
    trapper = cargar("trapper")
    c = Creature(trapper)
    world.add_creature(c, 2, 0)
    bicho(world, 3, 0, "fireflies")          # adyacente
    turno(trapper, c, world)
    assert c.x < 2                            # escapa


# ---------------- Humo a tres bandas ----------------

def test_tres_facciones_corrida_larga_sin_errores():
    from world.entities import Refugio, Hive
    world = mundo_grass(12, 12)
    world.grid.cell_at(2, 2).occupant = Refugio()
    world.grid.cell_at(9, 9).occupant = Hive()
    world.grid.cell_at(6, 6).occupant = Object("Supplies", "$", 100)
    for nombre, (sx, sy) in [("soldier", (3, 2)), ("scavenger", (2, 3)),
                             ("runner", (9, 8)), ("clicker", (8, 9)),
                             ("raider", (6, 1)), ("ranger", (1, 6)),
                             ("baiter", (6, 10)), ("trapper", (10, 6))]:
        world.add_creature(Creature(cargar(nombre)), sx, sy)
    sim = Simulation(world)
    for _ in range(50):
        sim.run_tick()
    assert world.errors == []                 # ningún instinto reventó en 50 ticks a 3 bandas


# ---------------- Ranger: rearme de Supplies al quedarse sin balas ----------------

def test_ranger_sin_balas_se_rearma_de_supplies():
    world = mundo_grass(6, 1)
    sp = cargar("ranger")
    r = Creature(sp); r.ammo = 0
    world.add_creature(r, 0, 0)
    world.grid.cell_at(1, 0).occupant = Object("Supplies", "$", 100)
    turno(sp, r, world)
    assert r.last_action.name == "reload" and r.ammo == 6
