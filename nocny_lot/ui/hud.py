"""HUD lotu: cztery narożniki informacji, combo u góry i wyskakujące punkty przy kominach.

Środek ekranu zostaje pusty dla celownika i kominów (zasada czytelności z docs/DESIGN.md).
pygame.draw: https://pyga.me/docs/ref/draw.html
transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

from nocny_lot.config import CUTOUT_RED, FIR_GREEN, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from nocny_lot.core.easing import damp, ease_out_back
from nocny_lot.ui.widgets import pill_bar, sprite_icon, star_shape

if TYPE_CHECKING:
    from nocny_lot.app import App
    from nocny_lot.world.world import World

Color = tuple[int, int, int]
MARGIN = 24


@dataclass(slots=True)
class Popup:
    text: str
    x: float
    y: float
    z: float
    color: Color
    size: int
    t: float = 0.0
    life: float = 1.1


def _format_score(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _format_km(meters: float) -> str:
    return f"{meters / 1000:.1f} km".replace(".", ",")


class Hud:
    def __init__(self, app: App) -> None:
        self.app = app
        self.popups: list[Popup] = []
        self.shown_score = 0.0
        self.combo_bump = 1.0
        self.star_bump = 1.0
        self.damage = 0.0
        self.last_multiplier = 1
        self.t = 0.0
        self._vignette = self._build_vignette()
        self._icons: dict[tuple[str, int, bool], pygame.Surface] = {}

    def _icon(self, key: str, height: int, dim: bool = False) -> pygame.Surface:
        cache_key = (key, height, dim)
        surf = self._icons.get(cache_key)
        if surf is None:
            surf = sprite_icon(self.app, key, height)
            if dim:
                surf = surf.copy()
                surf.set_alpha(55)
            self._icons[cache_key] = surf
        return surf

    @staticmethod
    def _build_vignette() -> pygame.Surface:
        """Czerwona winieta przy trafieniu: gradient od krawędzi."""
        small = pygame.Surface((64, 36), pygame.SRCALPHA)
        for y in range(36):
            for x in range(64):
                dx, dy = (x - 31.5) / 32, (y - 17.5) / 18
                d = min(1.0, math.sqrt(dx * dx + dy * dy))
                small.set_at((x, y), (*CUTOUT_RED, int(220 * max(0.0, d - 0.55) / 0.45)))
        return pygame.transform.smoothscale(small, (SCREEN_W, SCREEN_H))

    # --- zdarzenia ---------------------------------------------------------------
    def popup(self, text: str, pos: tuple[float, float, float], color: Color = STAR_GOLD, size: int = 30) -> None:
        self.popups.append(Popup(text, *pos, color, size))

    def bump_combo(self) -> None:
        self.combo_bump = 0.0

    def bump_star(self) -> None:
        self.star_bump = 0.0

    def hurt(self) -> None:
        self.damage = 1.0

    # --- aktualizacja -----------------------------------------------------------
    def update(self, dt: float, world: World) -> None:
        self.t += dt
        self.shown_score = damp(self.shown_score, world.session.score, 9.0, dt)
        if abs(self.shown_score - world.session.score) < 1:
            self.shown_score = world.session.score
        self.combo_bump = min(1.0, self.combo_bump + dt * 3.0)
        self.star_bump = min(1.0, self.star_bump + dt * 4.0)
        self.damage = max(0.0, self.damage - dt * 1.8)
        for p in self.popups:
            p.t += dt
        self.popups = [p for p in self.popups if p.t < p.life]

    # --- rysowanie -------------------------------------------------------------
    def draw(self, target: pygame.Surface, world: World) -> None:
        if self.damage > 0:
            self._vignette.set_alpha(int(255 * self.damage))
            target.blit(self._vignette, (0, 0))
        self._draw_popups(target, world)
        self._draw_deliveries(target, world)
        self._draw_progress(target, world)
        self._draw_score(target, world)
        self._draw_hearts_and_bag(target, world)
        self._draw_abilities(target, world)
        self._draw_combo(target, world)

    def _draw_popups(self, target: pygame.Surface, world: World) -> None:
        fonts = self.app.fonts
        for p in self.popups:
            proj = world.camera.project(p.x, p.y, p.z)
            if proj is None:
                continue
            k = p.t / p.life
            rise = 60 * (1 - (1 - k) ** 2)
            alpha = int(255 * min(1.0, (1 - k) * 2.2))
            scale = 0.7 + 0.3 * ease_out_back(min(1.0, p.t * 5))
            fonts.draw(target, p.text, int(p.size * scale), p.color, (proj[0], proj[1] - 30 - rise), align="center", alpha=alpha)

    def _draw_deliveries(self, target: pygame.Surface, world: World) -> None:
        fonts = self.app.fonts
        s = world.session
        x, y = MARGIN, MARGIN - 4
        target.blit(self._icon("gift_0_0", 34), (x - 4, y - 2))
        if world.night.endless:
            fonts.draw(target, _format_km(s.distance), 30, SNOW, (x + 40, y))
            fonts.draw(target, f"Doręczone: {s.deliveries}", 16, MUTED, (x + 42, y + 36), role="body")
            return
        reached = s.deliveries >= s.target
        rect = fonts.draw(target, f"{s.deliveries}", 30, FIR_GREEN if reached else SNOW, (x + 40, y))
        fonts.draw(target, f"/ {s.target}", 22, MUTED, (rect.right + 6, y + 7))
        pill_bar(target, (x + 42, y + 40, 150, 6), s.deliveries / max(1, s.target), FIR_GREEN if reached else STAR_GOLD)
        fonts.draw(target, "prezentów doręczonych", 14, MUTED, (x + 42, y + 50), role="body")

    def _draw_progress(self, target: pygame.Surface, world: World) -> None:
        fonts = self.app.fonts
        cx = SCREEN_W // 2
        k = world.krampus
        if k is not None and not k.entering:
            w = 360
            fonts.draw(target, "Krampus", 18, CUTOUT_RED, (cx, 16), align="center")
            pill_bar(target, (cx - w // 2, 44, w, 8), k.hp / k.MAX_HP, CUTOUT_RED)
            return
        if world.night.endless:
            return
        w = 380
        y = 30
        pill_bar(target, (cx - w // 2, y, w, 4), world.progress, (255, 170, 110), track_alpha=45)
        mx = cx - w // 2 + w * world.progress
        self.app.art.glows.draw(target, (255, 200, 120), mx, y + 2, 14, 0.8)
        pygame.draw.circle(target, SNOW, (mx, y + 2), 5)
        left = max(0.0, world.night.length - world.player.z)
        fonts.draw(target, f"do świtu {_format_km(left)}", 15, MUTED, (cx, y + 12), role="body", align="center")

    def _draw_score(self, target: pygame.Surface, world: World) -> None:
        fonts = self.app.fonts
        x = SCREEN_W - MARGIN
        fonts.draw(target, _format_score(int(self.shown_score)), 38, SNOW, (x, MARGIN - 8), align="right")
        scale = 0.8 + 0.2 * ease_out_back(self.star_bump)
        rect = fonts.draw(target, str(world.session.stars), 22, STAR_GOLD, (x, MARGIN + 38), align="right")
        star_shape(target, rect.left - 16, rect.centery, 9 * scale, STAR_GOLD)

    def _draw_hearts_and_bag(self, target: pygame.Surface, world: World) -> None:
        p = world.player
        y = SCREEN_H - MARGIN - 34
        for i in range(p.stats.max_hearts):
            target.blit(self._icon("heart", 34, dim=i >= p.hearts), (MARGIN - 4 + i * 34, y))
        bx = MARGIN + p.stats.max_hearts * 34 + 18
        gift = self._icon("gift_2_0", 32)
        target.blit(gift, (bx, y))
        low = p.gifts <= 3
        color = CUTOUT_RED if low and int(self.t * 3) % 2 == 0 else SNOW
        self.app.fonts.draw(target, f"× {p.gifts}", 24, color, (bx + 36, y + 3))

    def _draw_abilities(self, target: pygame.Surface, world: World) -> None:
        p = world.player
        fonts = self.app.fonts
        right = SCREEN_W - MARGIN
        y = SCREEN_H - MARGIN - 20
        bar_w = 170
        pill_bar(target, (right - bar_w, y, bar_w, 8), p.stamina / p.stats.stamina_max, (120, 230, 255) if p.boosting else (150, 200, 255))
        fonts.draw(target, "renifery", 14, MUTED, (right - bar_w, y - 20), role="body")
        full = int(p.snow_charges)
        for i in range(p.stats.snow_charges):
            target.blit(self._icon("snowball", 24, dim=i >= full), (right - 26 - i * 26, y - 54))
        fonts.draw(target, "śnieżki", 14, MUTED, (right - p.stats.snow_charges * 26 - 4, y - 50), role="body", align="right")

    def _draw_combo(self, target: pygame.Surface, world: World) -> None:
        s = world.session
        if s.combo < 2:
            return
        fonts = self.app.fonts
        cx = SCREEN_W // 2
        scale = 0.75 + 0.25 * ease_out_back(self.combo_bump)
        y = 70
        rect = fonts.draw(target, f"×{s.multiplier}", int(40 * scale), STAR_GOLD, (cx, y), align="center")
        fonts.draw(target, f"seria {s.combo}", 15, MUTED, (cx, rect.bottom - 2), role="body", align="center")


def draw_crosshair(target: pygame.Surface, pos: tuple[int, int], color: Color = SNOW) -> None:
    x, y = pos
    pygame.draw.circle(target, color, (x, y), 9, 2)
    pygame.draw.circle(target, color, (x, y), 2)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        pygame.draw.line(target, color, (x + dx * 13, y + dy * 13), (x + dx * 18, y + dy * 18), 2)
