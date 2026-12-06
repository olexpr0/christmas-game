"""Warsztat elfów: ulepszenia sań kupowane za zebrane gwiazdki.

pygame.Rect: https://pyga.me/docs/ref/rect.html
Flagi mieszania (BLEND_RGB_ADD): https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import math
from collections.abc import Callable

import pygame

from nocny_lot.art.palette import VILLAGE
from nocny_lot.config import CUTOUT_RED, INK, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from nocny_lot.core.easing import damp, ease_out_back
from nocny_lot.core.input import MOUSE_LEFT, Action
from nocny_lot.core.scene import Scene
from nocny_lot.gameplay.upgrades import MAX_LEVEL, UPGRADES, SleighStats, stats_for
from nocny_lot.ui.widgets import StarCursor, keycap, panel, star_shape

ROW_H = 66
ROW_GAP = 10
LIST_X, LIST_Y = 96, 160
LIST_W = 720
STATS_RECT = pygame.Rect(860, 160, 356, 446)

# Statystyki sań pokazywane w panelu obok listy: (etykieta, funkcja formatująca).
STAT_ROWS: tuple[tuple[str, Callable[[SleighStats], str]], ...] = (
    ("Serca", lambda s: str(s.max_hearts)),
    ("Prezenty na start", lambda s: str(s.capacity)),
    ("Przyspieszenie", lambda s: f"{s.stamina_max:.1f} s".replace(".", ",")),
    ("Śnieżki", lambda s: str(s.snow_charges)),
    ("Naprowadzanie", lambda s: f"{s.assist_radius:.1f} m".replace(".", ",")),
    ("Zasięg magnesu", lambda s: f"{s.magnet_radius:.1f} m".replace(".", ",")),
)


class WorkshopScene(Scene):
    def __init__(self, app, back: Callable[[], Scene]) -> None:
        super().__init__(app)
        self.back = back
        self.index = 0
        self.t = 0.0
        self.shake = 0.0
        self.pops = [1.0] * len(UPGRADES)
        self.highlight_y = float(self._row_y(0))
        self.cursor = StarCursor(app)
        self.cursor.move_to(LIST_X - 28, self._row_y(0) + ROW_H / 2, snap=True)
        self.background = self._background()

    def _background(self) -> pygame.Surface:
        """Ciepłe światło warsztatu: ciemny atrament z bursztynową poświatą w rogu."""
        surf = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        surf.fill(INK)
        glow = self.app.art.glows.get((120, 70, 30), 520, 1.0)
        surf.blit(glow, (SCREEN_W - 620, SCREEN_H - 720), special_flags=pygame.BLEND_RGB_ADD)
        glow2 = self.app.art.glows.get(VILLAGE.sky_mid, 600, 1.0)
        surf.blit(glow2, (-500, -700), special_flags=pygame.BLEND_RGB_ADD)
        return surf

    def enter(self) -> None:
        self.app.audio.play_music("menu")

    @staticmethod
    def _row_y(i: int) -> int:
        return LIST_Y + i * (ROW_H + ROW_GAP)

    def _buy(self) -> None:
        upgrade = UPGRADES[self.index]
        save = self.app.save
        level = save.upgrade_level(upgrade.id)
        cost = upgrade.cost(level)
        if cost is None or save.stars < cost:
            self.app.audio.play("deny")
            self.shake = 1.0
            return
        save.stars -= cost
        save.upgrades[upgrade.id] = level + 1
        save.save()
        self.pops[self.index] = 0.0
        self.app.audio.play("buy")

    def _select(self, i: int) -> None:
        if i != self.index:
            self.index = i
            self.app.audio.play("ui_move")

    def update(self, dt: float) -> None:
        self.t += dt
        inp = self.app.input
        if inp.pressed(Action.UP):
            self._select((self.index - 1) % len(UPGRADES))
        elif inp.pressed(Action.DOWN):
            self._select((self.index + 1) % len(UPGRADES))
        for i in range(len(UPGRADES)):
            rect = pygame.Rect(LIST_X - 16, self._row_y(i), LIST_W, ROW_H)
            if inp.mouse_active and rect.collidepoint(inp.mouse_pos):
                self._select(i)
                if inp.mouse_clicked(MOUSE_LEFT):
                    self._buy()
        if inp.pressed(Action.CONFIRM):
            self._buy()
        elif inp.pressed(Action.BACK):
            self.app.audio.play("ui_back")
            self.app.scenes.switch(self.back())
        self.shake = max(0.0, self.shake - dt * 4)
        self.pops = [min(1.0, p + dt * 3) for p in self.pops]
        self.highlight_y = damp(self.highlight_y, self._row_y(self.index), 16.0, dt)
        self.cursor.move_to(LIST_X - 28, self._row_y(self.index) + ROW_H / 2)
        self.cursor.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        fonts = self.app.fonts
        save = self.app.save
        fonts.draw(surface, "Warsztat elfów", 44, SNOW, (LIST_X - 16, 52))
        fonts.draw(surface, "Gwiazdki zebrane w locie zamieniamy na lepsze sanie.", 19, MUTED, (LIST_X - 14, 110), role="body")
        balance = fonts.draw(surface, str(save.stars), 44, STAR_GOLD, (STATS_RECT.right, 52), align="right")
        star_shape(surface, balance.left - 26, balance.centery + 2, 15, STAR_GOLD)

        shake_x = math.sin(self.t * 60) * 8 * self.shake
        panel(surface, (LIST_X - 16 + shake_x, self.highlight_y, LIST_W, ROW_H), alpha=150, radius=14, border=48, color=(36, 48, 100))
        for i, upgrade in enumerate(UPGRADES):
            y = self._row_y(i)
            level = save.upgrade_level(upgrade.id)
            cost = upgrade.cost(level)
            selected = i == self.index
            fonts.draw(surface, upgrade.name, 25, SNOW if selected else MUTED, (LIST_X + 8, y + 7))
            fonts.draw(surface, upgrade.description, 16, MUTED, (LIST_X + 10, y + 39), role="body", shadow=False)
            px = LIST_X + 400
            for lv in range(MAX_LEVEL):
                filled = lv < level
                k = ease_out_back(self.pops[i]) if filled and lv == level - 1 else 1.0
                w, h = 30 * k, 8 * k
                rect = pygame.Rect(0, 0, w, h)
                rect.center = (px + lv * 38 + 15, y + ROW_H // 2)
                pygame.draw.rect(surface, STAR_GOLD if filled else (70, 80, 122), rect, border_radius=4)
            right = LIST_X + LIST_W - 40
            if cost is None:
                fonts.draw(surface, "maks.", 22, MUTED, (right, y + 24), align="right")
            else:
                affordable = save.stars >= cost
                r = fonts.draw(surface, str(cost), 24, STAR_GOLD if affordable else CUTOUT_RED, (right, y + 22), align="right")
                star_shape(surface, r.left - 14, r.centery + 1, 8, STAR_GOLD if affordable else CUTOUT_RED)
        self.cursor.draw(surface)
        self._draw_stats(surface)
        self._draw_footer(surface)

    def _draw_stats(self, surface: pygame.Surface) -> None:
        """Obecne statystyki sań i podgląd zmiany po zakupie zaznaczonego ulepszenia."""
        fonts = self.app.fonts
        levels = dict(self.app.save.upgrades)
        now = stats_for(levels)
        upgrade = UPGRADES[self.index]
        levels[upgrade.id] = min(MAX_LEVEL, levels.get(upgrade.id, 0) + 1)
        after = stats_for(levels)
        panel(surface, STATS_RECT)
        x, y = STATS_RECT.x + 28, STATS_RECT.y + 24
        fonts.draw(surface, "Twoje sanie", 24, SNOW, (x, y))
        y += 54
        for label, fmt in STAT_ROWS:
            current, upgraded = fmt(now), fmt(after)
            fonts.draw(surface, label, 16, MUTED, (x, y), role="body", shadow=False)
            right = STATS_RECT.right - 28
            if upgraded != current:
                r = fonts.draw(surface, upgraded, 22, STAR_GOLD, (right, y - 4), align="right", shadow=False)
                # Strzałka z Segoe UI: Bahnschrift nie ma glifu "→".
                fonts.draw(surface, f"{current}  →", 18, MUTED, (r.left - 8, y - 1), role="body", align="right", shadow=False)
            else:
                fonts.draw(surface, current, 22, SNOW, (right, y - 4), align="right", shadow=False)
            y += 56

    def _draw_footer(self, surface: pygame.Surface) -> None:
        fonts = self.app.fonts
        x, y = LIST_X - 16, SCREEN_H - 66
        w = keycap(self.app, surface, "Enter", x, y)
        r = fonts.draw(surface, "kup", 17, MUTED, (x + w + 10, y + 6), role="body", shadow=False)
        w2 = keycap(self.app, surface, "Esc", r.right + 28, y)
        fonts.draw(surface, "wróć", 17, MUTED, (r.right + 38 + w2, y + 6), role="body", shadow=False)
