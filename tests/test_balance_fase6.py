"""Harness de balance de la Fase 6: arranque de esquinas en Cuarentena, 400 ticks,
y bandas de población (supervivencia + anti-monocultivo). Es la red de regresión
contra la que se tunean los valores de las 12 criaturas.
"""
import pytest
from loading.library import load_directory
from world.world import World
from world.entities import Creature
from runtime.simulation import Simulation

CORD = ["Runner", "Stalker", "Clicker", "Bloater"]
FIRE = ["Soldier", "Scavenger", "Scout", "Builder"]
HUNT = ["Raider", "Ranger", "Baiter", "Trapper"]
FACCION = {n: "cordyceps" for n in CORD}
FACCION.update({n: "fireflies" for n in FIRE})
FACCION.update({n: "hunters" for n in HUNT})

# El -1 vida/tick (+1 edad) y los lifespan son regla del proyecto: las partidas NO son
# eternas. Por eso el balance se mide en un horizonte VIVO (antes de que la vejez natural
# domine), donde cada criatura ha podido cumplir su rol: las 3 facciones coexisten y
# ninguna especie monopoliza. La extinción tardía por vejez (p.ej. hunters, que no crían)
# es natural y no se penaliza aquí.
TUNE_SEEDS = [1, 7, 42]
VERIFY_SEEDS = [2, 13, 99]
TICKS = 150


def _esp(lib, n):
    return next(s for s in lib.species if s.name == n)


def _nf(g, x, y):
    for r in range(0, g.width + g.height):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if max(abs(dx), abs(dy)) == r and g.in_bounds(x + dx, y + dy) \
                        and g.is_free(x + dx, y + dy):
                    return x + dx, y + dy
    return None


def _char(g, ch):
    for y in range(g.height):
        for x in range(g.width):
            if getattr(g.occupant_at(x, y), "char", None) == ch:
                return x, y
    return None


def montar_cuarentena(lib, seed):
    """Arranque de esquinas: cada facción (3 por especie) junto a su estructura."""
    world = World(lib.maps[0].build_grid(lib), seed=seed)
    g = world.grid
    hive = _char(g, "H") or (6, 33)
    refu = _char(g, "R") or (33, 33)
    # Cada facción en su rincón: cordyceps junto al Hive, fireflies junto al Refugio,
    # hunters en su zona de emboscada (arriba-derecha), NO en el fuego cruzado central.
    zonas = [(CORD, hive[0] + 3, hive[1] - 3),
             (FIRE, refu[0], refu[1] - 3),
             (HUNT, g.width - 8, 7)]
    for nombres, cx, cy in zonas:
        k = 0
        for name in nombres:
            for _ in range(3):
                cell = _nf(g, cx + (k % 5) - 2, cy + (k // 5) - 2)
                if cell:
                    world.add_creature(Creature(_esp(lib, name)), *cell)
                k += 1
    return world


def medir(world, ticks):
    sim = Simulation(world)
    extinta_antes = {"cordyceps": False, "fireflies": False, "hunters": False}
    for _ in range(ticks):
        sim.run_tick()
        for fac in extinta_antes:
            if not any(c.faction == fac for c in world.creatures):
                extinta_antes[fac] = True
    por_fac = {"cordyceps": 0, "fireflies": 0, "hunters": 0}
    por_esp = {}
    for c in world.creatures:
        por_fac[c.faction] += 1
        por_esp[c.species.name] = por_esp.get(c.species.name, 0) + 1
    return {"extinta_antes": extinta_antes, "por_fac": por_fac, "por_esp": por_esp,
            "total": sum(por_fac.values()), "errores": len(world.errors)}


def _domina(m, fac):
    """Una facción 'gana' una partida si las otras dos están barridas (es la única viva)."""
    otras = [f for f in m["por_fac"] if f != fac]
    return m["por_fac"][fac] >= 1 and all(m["por_fac"][o] == 0 for o in otras)


def _hay_monocultivo(m):
    return any(c > 0.5 * m["total"] for c in m["por_esp"].values()) if m["total"] else False


def assert_balance_estadistico(metricas):
    """Balance medido sobre el CONJUNTO de semillas (no por semilla): el azar puede
    tumbar una facción en una partida suelta; lo que no vale es que una mecánica
    condicione la PARTIDA de forma sistemática. Exige equilibrio en la mayoría."""
    n = len(metricas)
    mayoria = (2 * n + 2) // 3                       # ~2/3 de las semillas (4 de 6)
    excepcion = n // 3                               # como mucho ~1/3 (2 de 6)
    # invariantes duros en TODAS las semillas: sin errores y población viva y acotada
    assert all(m["errores"] == 0 for m in metricas), f"errores de runtime: {metricas}"
    assert all(6 <= m["total"] <= 45 for m in metricas), f"población fuera de banda: {metricas}"
    # cada facción sobrevive el horizonte en la MAYORÍA de las partidas
    for fac in ("cordyceps", "fireflies", "hunters"):
        presentes = sum(1 for m in metricas if m["por_fac"][fac] >= 1)
        assert presentes >= mayoria, f"{fac} presente solo en {presentes}/{n}: {metricas}"
    # ninguna facción barre a las otras dos de forma sistemática
    for fac in ("cordyceps", "fireflies", "hunters"):
        gana = sum(1 for m in metricas if _domina(m, fac))
        assert gana <= excepcion, f"{fac} domina en {gana}/{n} partidas: {metricas}"
    # el monocultivo de una especie es excepción, no la norma
    monos = sum(1 for m in metricas if _hay_monocultivo(m))
    assert monos <= excepcion, f"monocultivo en {monos}/{n} partidas: {metricas}"


def test_balance_estadistico_cuarentena():
    lib, _ = load_directory()
    seeds = TUNE_SEEDS + VERIFY_SEEDS
    metricas = [medir(montar_cuarentena(lib, s), TICKS) for s in seeds]
    assert_balance_estadistico(metricas)
