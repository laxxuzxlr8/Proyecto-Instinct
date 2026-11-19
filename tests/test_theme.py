from app import theme


def test_colores_de_faccion_tlou():
    assert theme.faction_color("cordyceps") == (130, 150, 70)
    assert theme.faction_color("fireflies") == (90, 210, 190)


def test_colores_de_elementos_nuevos():
    assert theme.terrain_color("Asphalt") == (55, 55, 62)
    assert theme.object_color("Car") == (110, 80, 70)


def test_colores_de_spores_y_shelter():
    assert theme.terrain_color("Spores") != theme.FALLBACK
    assert theme.terrain_color("Shelter") != theme.FALLBACK


def test_color_de_corpse():
    assert theme.object_color("Corpse") != theme.FALLBACK


def test_desconocido_usa_fallback():
    assert theme.faction_color("marcianos") == theme.FALLBACK
    assert theme.terrain_color("Queso") == theme.FALLBACK


def test_colores_de_supplies_y_barricade():
    assert theme.object_color("Supplies") != theme.FALLBACK
    assert theme.object_color("Barricade") != theme.FALLBACK


def test_colores_de_hunters_y_trap():
    assert theme.faction_color("hunters") == (200, 110, 60)
    assert theme.object_color("Trap") == (140, 120, 95)


def test_colores_de_arboles():
    assert theme.object_color("Tree") != theme.FALLBACK
    assert theme.object_color("DeadTree") != theme.FALLBACK
    assert theme.object_color("Tree") != theme.object_color("DeadTree")


def test_color_de_refugio():
    assert theme.object_color("Refugio") != theme.FALLBACK


def test_color_de_hive():
    assert theme.object_color("Hive") != theme.FALLBACK


def test_color_de_water():
    assert theme.terrain_color("Water") != theme.FALLBACK
