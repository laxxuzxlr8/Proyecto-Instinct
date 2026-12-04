"""Dibuja un World sobre una superficie: terrenos, objetos y criaturas.

No abre ninguna ventana; recibe la Surface donde pintar, así que se puede probar
en memoria. El color de cada criatura es el de su facción, con la inicial de la
especie encima.
"""
import pygame

from app.sprites import (SpriteCache, terrain_sprite_key, creature_sprite_key,
                         object_sprite_key, COVER_OVERLAY, SPRITE_FACES_RIGHT)
from app.inspector import inspect_lines
from app.layout import PANEL_PAD
from runtime.noise import noise_field, SHOOT_LOUDNESS

SELECTED = (70, 70, 90)        # fondo de la fila activa del panel
ROW_BG = (44, 44, 54)          # fondo de una fila normal
SELECT_COLOR = (255, 230, 80)  # resaltado de lo inspeccionado
TRACER_COLOR = (220, 40, 40)   # línea de la trazadora de disparo (roja)
FONT_SIZE = 22                 # texto del panel y del log (independiente del zoom del mundo)

LOG_COLORS = {                 # color del feed por tipo de evento
    "say":       (220, 220, 220),
    "death":     (230, 140, 60),
    "error":     (230, 80, 80),
    "loaderror": (230, 80, 80),
    "infection": (120, 200, 90),
    "birth":     (90, 190, 220),
    "roar":      (210, 200, 120),
}


class Renderer:
    FX_COLORS = {"death": (120, 120, 120), "birth": (235, 235, 210),
                 "poof": (170, 150, 120), "convert": (120, 200, 90),
                 "roar": (210, 200, 120), "destroy": (210, 90, 70)}
    FX_REACH = {"roar": 4}        # multiplicador del radio del anillo (1 si no está listado)

    def __init__(self, layout, theme, sprites=None):
        self.layout = layout
        self.theme = theme
        self.sprites = sprites if sprites is not None else SpriteCache(tile_w=layout.TILE_W)
        self._font = None

    def on_zoom_changed(self):
        """Reconstruye el cache de sprites al tamaño efectivo del tile cuando el
        zoom cambia, para que los sprites se vean nítidos. Con un cache de prueba
        (sin disco) no hace nada."""
        if isinstance(self.sprites, SpriteCache):
            self.sprites = SpriteCache(tile_w=self.layout.TILE_W)

    def build_scene(self, world, animator=None, effects=None, highlight=None, noise=None):
        """Fase 1 (pura): ordena qué dibujar y dónde, sin tocar pygame.
        Suelo de atrás hacia delante, rejilla encima, y ocupantes ordenados por
        profundidad (y-sorting). Las criaturas se dibujan en su posición
        interpolada (flotante) si hay animator, con su tinte de efectos si lo hay;
        al final se añaden los overlays transitorios encima de todo. Si highlight
        es una casilla (gx, gy), se inserta su rombo de resaltado tras la rejilla y
        bajo los ocupantes (para que los sprites lo tapen). Devuelve una lista de
        órdenes de dibujo."""
        grid = world.grid
        scene = []
        celdas = [(x, y) for y in range(grid.height) for x in range(grid.width)]
        # 1) suelo, de atrás hacia delante
        for x, y in sorted(celdas, key=lambda c: c[0] + c[1]):
            terrain = grid.terrain_at(x, y)
            key = terrain_sprite_key(terrain.name)
            cx, cy = self.layout.project(x, y)
            scene.append(("floor", key if self.sprites.get(key) else None,
                          self.theme.terrain_color(terrain.name), cx, cy))
            if terrain.is_sheltered:        # decal del refugio (proyectado por el Refugio): sobre el suelo, bajo los ocupantes
                scene.append(("shelter", "shelter" if self.sprites.get("shelter") else None,
                              self.theme.terrain_color("Shelter"), cx, cy))
        # 2) rejilla de rombos (encima del suelo, debajo de los ocupantes)
        for x, y in celdas:
            scene.append(("grid", self.layout.cell_corners(x, y)))
        if noise:                        # visor de ruido: tinte de calor bajo los ocupantes
            for (nx, ny), nivel in noise.items():
                cx, cy = self.layout.project(nx, ny)
                scene.append(("noise", self.theme.noise_heat_color(nivel), cx, cy))
        if highlight is not None:        # resaltado sobre el terreno, bajo los ocupantes
            scene.append(("highlight", self.layout.cell_corners(*highlight)))
        if effects is not None:          # trazadoras de disparo: sobre el terreno, bajo las entidades
            for x, y, tx, ty, progreso in effects.tracers():
                x1, y1 = self.layout.project(x, y)
                x2, y2 = self.layout.project(tx, ty)
                scene.append(("tracer", x1, y1, x2, y2, progreso))
        # 3) ocupantes por profundidad (x+y, y, capa). Los objetos no se mueven:
        # van por casilla. Las criaturas van por su posición interpolada, así su
        # profundidad se recalcula durante el deslizamiento. Las esporas van en la
        # capa más alta de SU casilla (velan a su ocupante), pero por debajo de lo
        # que haya DELANTE: una criatura más cercana se pinta encima de la nube.
        depth_items = []
        refugios = self._refugio_positions(world)   # para orientar los muros hacia su base
        for x, y in celdas:
            cx, cy = self.layout.project(x, y)
            occ = grid.occupant_at(x, y)
            if occ is not None and occ not in world.creatures:
                okey = object_sprite_key(occ.name)   # None si el objeto no tiene arte
                flip = self._barricade_flip(x, y, refugios) if occ.name == "Barricade" else False
                tint = effects.tint_of(occ) if effects is not None else None   # rojo si recibió daño
                depth_items.append((x + y, y, 0, ("billboard", okey if self.sprites.get(okey) else None,
                                                  self.theme.object_color(occ.name), cx, cy, "object", flip, tint)))
            if grid.terrain_at(x, y).name == "Cover" and self.sprites.get(COVER_OVERLAY):
                depth_items.append((x + y, y, 1, ("billboard", COVER_OVERLAY, None, cx, cy, "cover", False, None)))
            if grid.terrain_at(x, y).spores is not None:
                depth_items.append((x + y, y, 2, ("spores", "spores" if self.sprites.get("spores") else None,
                                                  self.theme.terrain_color("Spores"), cx, cy)))
        for occ in world.creatures:
            gx, gy = self._creature_pos(occ, animator)
            if effects is not None:
                ox, oy = effects.lunge_offset_of(occ)    # empujón de ataque (sub-casilla)
                gx += ox
                gy += oy
            cx, cy = self.layout.project(gx, gy)
            ckey = creature_sprite_key(occ.species.name)   # None si la especie no tiene arte
            tint = effects.tint_of(occ) if effects is not None else None
            depth_items.append((gx + gy, gy, 0, ("billboard", ckey if self.sprites.get(ckey) else None,
                                                 self.theme.faction_color(occ.faction), cx, cy, "creature",
                                                 self._creature_flip(occ, animator), tint)))
        for item in sorted(depth_items, key=lambda b: (b[0], b[1], b[2])):
            scene.append(item[3])
        if effects is not None:        # overlays transitorios: pasada final, encima de todo
            for kind, gx, gy, progreso in effects.overlays():
                cx, cy = self.layout.project(gx, gy)
                scene.append(("fx", kind, cx, cy, progreso))
        return scene

    def _refugio_positions(self, world):
        """Casillas (x, y) de los Refugios del mapa, para orientar los muros."""
        grid = world.grid
        return [(x, y) for y in range(grid.height) for x in range(grid.width)
                if (occ := grid.occupant_at(x, y)) is not None
                and occ not in world.creatures and occ.name == "Refugio"]

    def _barricade_flip(self, bx, by, refugios):
        """Un muro mira al Refugio más cercano (distancia Chebyshev): si cae en su
        lado NORTE/SUR (|dy| >= |dx|, incluida la diagonal exacta) se voltea el
        sprite —que mira al norte por defecto—; en el lado ESTE/OESTE se deja igual.
        Sin refugios en el mapa, no se voltea."""
        if not refugios:
            return False
        rx, ry = min(refugios, key=lambda r: max(abs(bx - r[0]), abs(by - r[1])))
        return abs(by - ry) >= abs(bx - rx)

    def _creature_pos(self, creature, animator):
        """Posición (en casillas) donde dibujar la criatura: la interpolada del
        animator si hay deslizamiento en curso, o su casilla entera si no."""
        if animator is not None:
            interpolada = animator.pos_of(creature)
            if interpolada is not None:
                return interpolada
        return (creature.x, creature.y)

    def _creature_flip(self, creature, animator):
        """Si hay que voltear el sprite: el arte mira a la derecha por defecto
        (SPRITE_FACES_RIGHT), así que se voltea cuando la criatura mira a la izquierda."""
        faces_left = animator.facing_of(creature) if animator is not None else False
        return faces_left if SPRITE_FACES_RIGHT else not faces_left

    def paint(self, surface, scene):
        """Fase 2 (pygame): recorre la lista y la dibuja."""
        for cmd in scene:
            if cmd[0] == "floor":
                _tag, key, color, cx, cy = cmd
                self._paint_floor(surface, key, color, cx, cy)
            elif cmd[0] == "grid":
                pygame.draw.lines(surface, self.theme.GRID_LINE, True, cmd[1], 1)
            elif cmd[0] == "highlight":
                pygame.draw.lines(surface, SELECT_COLOR, True, cmd[1], 3)
            elif cmd[0] in ("shelter", "spores"):
                _tag, key, color, cx, cy = cmd
                self._paint_overlay(surface, key, color, cx, cy)
            elif cmd[0] == "fx":
                _tag, kind, cx, cy, progreso = cmd
                self._paint_fx(surface, kind, cx, cy, progreso)
            elif cmd[0] == "tracer":
                _tag, x1, y1, x2, y2, progreso = cmd
                self._paint_tracer(surface, x1, y1, x2, y2, progreso)
            elif cmd[0] == "noise":
                _tag, color, cx, cy = cmd
                r, g, b, a = color
                self._translucent_diamond(surface, (r, g, b), cx, cy, alpha=a)
            else:  # billboard
                _tag, key, color, cx, cy, kind, flip, tint = cmd
                self._paint_billboard(surface, key, color, cx, cy, kind, flip, tint)

    def _paint_floor(self, surface, key, color, cx, cy):
        sprite = self.sprites.get(key) if key else None
        if sprite is not None:
            surface.blit(sprite.surface, (cx - sprite.ax, cy - sprite.ay))   # ancla en el centro del rombo
        else:
            pygame.draw.polygon(surface, color, self._diamond(cx, cy))

    def _paint_billboard(self, surface, key, color, cx, cy, kind, flip=False, tint=None):
        sprite = self.sprites.get(key, flip) if key else None
        if sprite is not None:
            surface.blit(sprite.surface, (cx - sprite.ax, cy - sprite.ay))   # ancla en la base
            if tint is not None:
                self._tint_sprite(surface, sprite, cx, cy, tint)
        elif kind == "creature":
            r = max(3, self.layout.half_h - 2)
            pygame.draw.circle(surface, self._blend(color, tint), (cx, cy), r)
        elif kind == "object":
            pygame.draw.polygon(surface, self._blend(color, tint), self._diamond(cx, cy))
        # kind == "cover" sin sprite: no se dibuja (fallback = solo el suelo)

    def _blend(self, base, tint):
        """Mezcla el color base hacia el tinte según su alfa (fallback de color)."""
        if tint is None:
            return base
        r, g, b, a = tint
        t = a / 255
        return tuple(round(base[i] * (1 - t) + (r, g, b)[i] * t) for i in range(3))

    def _tint_sprite(self, surface, sprite, cx, cy, tint):
        """Pinta un overlay del color del tinte recortado a la silueta del sprite
        (el alfa del PNG limita el tinte a la figura)."""
        r, g, b, a = tint
        overlay = pygame.Surface(sprite.surface.get_size(), pygame.SRCALPHA)
        overlay.fill((r, g, b, a))
        overlay.blit(sprite.surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(overlay, (cx - sprite.ax, cy - sprite.ay))

    def _paint_fx(self, surface, kind, cx, cy, progreso):
        """Overlay procedural: un anillo que se expande y se apaga con el progreso.
        El rugido usa un alcance mayor (onda sonora ancha)."""
        color = self.FX_COLORS.get(kind, (220, 220, 220))
        base = max(4, self.layout.half_h) * self.FX_REACH.get(kind, 1)
        radius = int(base * (0.4 + progreso))
        alpha = max(0, int(200 * (1 - progreso)))
        d = radius * 2 + 4
        capa = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(capa, (*color, alpha), (d // 2, d // 2), radius, max(2, radius // 4))
        surface.blit(capa, (cx - d // 2, cy - d // 2))

    def _paint_tracer(self, surface, x1, y1, x2, y2, progreso):
        """Pinta la trazadora de un disparo: una línea del tirador al impacto que
        se desvanece con el progreso. Se dibuja sobre una capa con alfa, porque
        pygame.draw.line no admite transparencia directa."""
        alpha = max(0, int(220 * (1 - progreso)))
        minx, miny = min(x1, x2), min(y1, y2)
        capa = pygame.Surface((abs(x2 - x1) + 4, abs(y2 - y1) + 4), pygame.SRCALPHA)
        pygame.draw.line(capa, (*TRACER_COLOR, alpha),
                         (x1 - minx + 2, y1 - miny + 2), (x2 - minx + 2, y2 - miny + 2), 3)
        surface.blit(capa, (minx - 2, miny - 2))

    def _paint_overlay(self, surface, key, color, cx, cy):
        """Pinta un overlay (decal de shelter / nube de esporas): el sprite si
        existe, o un rombo semitransparente de color como fallback."""
        sprite = self.sprites.get(key) if key else None
        if sprite is not None:
            surface.blit(sprite.surface, (cx - sprite.ax, cy - sprite.ay))
        else:
            self._translucent_diamond(surface, color, cx, cy)

    def _translucent_diamond(self, surface, color, cx, cy, alpha=110):
        """Dibuja el rombo de la casilla semitransparente (fallback de los overlays)."""
        hw, hh = self.layout.half_w, self.layout.half_h
        capa = pygame.Surface((hw * 2, hh * 2), pygame.SRCALPHA)
        pygame.draw.polygon(capa, (*color, alpha), [(hw, 0), (hw * 2, hh), (hw, hh * 2), (0, hh)])
        surface.blit(capa, (cx - hw, cy - hh))

    def _diamond(self, cx, cy):
        hw, hh = self.layout.half_w, self.layout.half_h
        return [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]

    def draw(self, surface, world, animator=None, effects=None, highlight=None, noise=None):
        surface.fill(self.theme.BACKGROUND)
        self.paint(surface, self.build_scene(world, animator, effects, highlight, noise))
        pygame.draw.rect(surface, self.theme.PANEL, self.layout.panel_rect())

    def _highlight_pos(self, target, animator):
        """Casilla (flotante) donde va el resaltado: la interpolada de la criatura
        (sigue su deslizamiento) o la casilla fija de un objeto/terreno."""
        if target[0] == "creature":
            c = target[1]
            pos = animator.pos_of(c) if animator is not None else None
            return pos if pos is not None else (c.x, c.y)
        return (target[1], target[2])

    def draw_inspector(self, surface, lines, rect):
        """Pinta las órdenes de inspect_lines (cabecera coloreada, separadores y
        líneas de texto), recortando a las que caben en el rect."""
        from app.layout import LOG_LINE_H
        x, y, w, h = rect
        cupo = max(0, h // LOG_LINE_H)
        for orden in lines[:cupo]:
            if orden[0] == "header":
                surface.blit(self._get_font().render(orden[1], True, orden[2]), (x, y))
            elif orden[0] == "sep":
                surface.blit(self._get_font().render(f"--- {orden[1]} ---", True, self.theme.GRID_LINE), (x, y))
            else:  # line
                surface.blit(self._get_font().render(orden[1], True, self.theme.TEXT), (x, y))
            y += LOG_LINE_H

    def _get_font(self):
        if self._font is None:
            if not pygame.font.get_init():
                pygame.font.init()
            self._font = pygame.font.SysFont(None, FONT_SIZE)
        return self._font

    def draw_preparation(self, surface, prep, log_lines=()):
        from app.preparation import panel_entries
        self.draw(surface, prep.world)
        entries = panel_entries(prep.library)
        for entry, rect in self.layout.panel_rows(entries):
            kind = entry[0]
            if kind == "title":
                self._draw_panel_title(surface, rect, entry[1])
            elif kind == "faction":
                self._draw_panel_faction(surface, rect, entry[1])
            elif kind == "species":
                self._draw_panel_row(surface, rect, entry[2],
                                     entry[1] == prep.species_index, indent=16)
            else:  # map
                self._draw_panel_row(surface, rect, entry[2],
                                     entry[1] == prep.map_index, indent=16)
        self.draw_buttons(surface, self.layout.panel_buttons("preparation"))
        self.draw_log(surface, log_lines, self.layout.log_rect("preparation", entries))

    def draw_running(self, surface, app):
        target = app.inspected_target()
        highlight = self._highlight_pos(target, app.animator) if target is not None else None
        campo_ruido = None
        if app.show_noise:                       # visor ON: nivel de ruido percibido por casilla
            grid = app.world.grid
            campo_ruido = noise_field(app.world.sounds_prev, grid.width, grid.height)
        self.draw(surface, app.world, app.animator, app.effects, highlight, campo_ruido)
        if app.show_noise:
            self._draw_noise_legend(surface)
        activos = {f"speed:{app.speed}"}                  # la velocidad activa siempre resaltada
        if app.paused:
            activos.add("pause")                          # y Pausa cuando está pausado
        self.draw_buttons(surface, self.layout.panel_buttons("running"), active=activos)
        self._draw_status(surface, app)
        self._draw_sim_title(surface)
        log_rect = self.layout.log_rect("running", inspecting=target is not None)
        if target is not None:
            insp_rect = self.layout.inspector_rect()
            self._draw_section_title(surface, insp_rect, "Inspector")
            self.draw_inspector(surface, inspect_lines(target, app.world), insp_rect)
        self._draw_section_title(surface, log_rect, "Log")
        self.draw_log(surface, app.log_lines(), log_rect)

    def _draw_noise_legend(self, surface):
        """Barra de escala de color (fuerte arriba, suave abajo) + aviso 'Ruido: ON'
        en la esquina inferior izquierda del viewport, para leer el mapa de calor."""
        x, y, w, h = 16, self.layout.window_height - 110, 18, 80
        for i in range(h):
            t = 1 - i / (h - 1)                  # i=0 arriba = intensidad maxima
            r, g, b, _a = self.theme.noise_heat_color(t * SHOOT_LOUDNESS)
            pygame.draw.line(surface, (r, g, b), (x, y + i), (x + w, y + i))
        font = self._get_font()
        surface.blit(font.render("Ruido: ON", True, self.theme.TEXT), (x, y - 20))
        surface.blit(font.render("+", True, self.theme.TEXT), (x + w + 5, y - 2))
        surface.blit(font.render("-", True, self.theme.TEXT), (x + w + 5, y + h - 14))

    def draw_log(self, surface, lines, rect):
        """Pinta el feed (lista de (tipo, texto)); cada línea con el color de su tipo."""
        from app.layout import LOG_LINE_H
        x, y, w, h = rect
        cupo = max(0, h // LOG_LINE_H)
        visibles = lines[-cupo:] if cupo else []
        for i, (kind, linea) in enumerate(visibles):
            color = LOG_COLORS.get(kind, self.theme.TEXT)
            texto = self._get_font().render(linea, True, color)
            surface.blit(texto, (x, y + i * LOG_LINE_H))
        return visibles

    def draw_buttons(self, surface, buttons, active=()):
        for btn_id, rect, label in buttons:
            self._draw_panel_row(surface, rect, label, selected=btn_id in active)

    def _draw_status(self, surface, app):
        linea = f"tick {app.world.tick}  vivas {len(app.world.creatures)}"
        texto = self._get_font().render(linea, True, self.theme.TEXT)
        surface.blit(texto, (self.layout.grid_pixels_width + 10, 10))

    def _draw_panel_row(self, surface, rect, label, selected, indent=6):
        pygame.draw.rect(surface, SELECTED if selected else ROW_BG, rect)
        texto = self._get_font().render(label, True, self.theme.TEXT)
        x, y, w, h = rect
        surface.blit(texto, texto.get_rect(midleft=(x + indent, y + h // 2)))

    def _draw_panel_title(self, surface, rect, text):
        """Título de sección (CRIATURAS / MAPAS): solo texto, sin fondo de fila."""
        x, y, w, h = rect
        texto = self._get_font().render(text, True, self.theme.TEXT)
        surface.blit(texto, texto.get_rect(midleft=(x + 2, y + h // 2)))

    def _draw_section_title(self, surface, rect, text):
        """Rótulo de una sección del panel, una línea por encima de su rect de contenido."""
        from app.layout import LOG_LINE_H
        x, y, _w, _h = rect
        surface.blit(self._get_font().render(text, True, self.theme.TEXT), (x, y - LOG_LINE_H))

    def _draw_sim_title(self, surface):
        """Título 'Simulación' sobre el bloque de botones."""
        x = self.layout.grid_pixels_width + PANEL_PAD
        y = self.layout.buttons_block_top("running")
        surface.blit(self._get_font().render("Simulación", True, self.theme.TEXT), (x, y))

    def _draw_panel_faction(self, surface, rect, faction):
        """Cabecera de facción: solo texto (una etiqueta, sin fondo: no es clicable)."""
        x, y, w, h = rect
        texto = self._get_font().render(faction.capitalize(), True, self.theme.TEXT)
        surface.blit(texto, texto.get_rect(midleft=(x + 8, y + h // 2)))
