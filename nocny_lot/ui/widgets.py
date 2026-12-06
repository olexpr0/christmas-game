"""Komponenty UI: szklane panele, menu z gwiazdką-kursorem, paski postępu, ikony i klawisze.

pygame.draw.rect (border_radius): https://pyga.me/docs/ref/draw.html#pygame.draw.rect
pygame.draw.polygon: https://pyga.me/docs/ref/draw.html#pygame.draw.polygon
pygame.Rect: https://pyga.me/docs/ref/rect.html
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

from nocny_lot.art.paint import star_points
from nocny_lot.config import INK, MUTED, SNOW, STAR_GOLD
from nocny_lot.core.easing import damp
from nocny_lot.core.input import MOUSE_LEFT, Action, Input

if TYPE_CHECKING:
    from nocny_lot.app import App

Color = tuple[int, int, int]

_PANEL_CACHE: dict[tuple, pygame.Surface] = {}


def panel(target: pygame.Surface, rect: pygame.Rect | tuple, alpha: int = 205, radius: int = 18, border: int = 34, color: Color = INK) -> None:
    """Półprzezroczysty "atramentowy" panel z cienką jasną krawędzią."""
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, alpha, radius, border, color)
    surf = _PANEL_CACHE.get(key)
    if surf is None:
        surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(surf, (*color, alpha), surf.get_rect(), border_radius=radius)
        if border:
            pygame.draw.rect(surf, (*SNOW, border), surf.get_rect(), width=1, border_radius=radius)
        _PANEL_CACHE[key] = surf
    target.blit(surf, rect)


def pill_bar(target: pygame.Surface, rect: pygame.Rect | tuple, value: float, color: Color, track_alpha: int = 60) -> None:
    rect = pygame.Rect(rect)
    radius = rect.h // 2
    panel(target, rect, alpha=track_alpha, radius=radius, border=0, color=SNOW)
    value = max(0.0, min(1.0, value))
    if value > 0:
        fill = rect.copy()
        fill.w = max(rect.h, int(rect.w * value))
        pygame.draw.rect(target, color, fill, border_radius=radius)


def star_shape(target: pygame.Surface, x: float, y: float, r: float, color: Color, filled: bool = True) -> None:
    pts = star_points(x, y, r, r * 0.45)
    if filled:
        pygame.draw.polygon(target, color, pts)
    else:
        pygame.draw.polygon(target, color, pts, width=max(1, int(r * 0.18)))


def keycap(app: App, target: pygame.Surface, label: str, x: int, y: int, size: int = 18) -> int:
    """Rysuje klawisz z etykietą; zwraca szerokość (do układania w rzędzie)."""
    text = app.fonts.render(label, size, SNOW, "display")
    w = max(text.get_width() + 18, size + 18)
    h = size + 14
    panel(target, (x, y, w, h), alpha=150, radius=8, border=70, color=(30, 40, 84))
    target.blit(text, (x + (w - text.get_width()) // 2, y + (h - text.get_height()) // 2))
    return w


class StarCursor:
    """Pierwsza gwiazdka jako kursor menu: płynnie dolatuje do zaznaczonej pozycji."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.x = self.y = -100.0
        self.tx = self.ty = -100.0
        self.t = 0.0

    def move_to(self, x: float, y: float, snap: bool = False) -> None:
        self.tx, self.ty = x, y
        if snap or self.x < -50:
            self.x, self.y = x, y

    def update(self, dt: float) -> None:
        self.t += dt
        self.x = damp(self.x, self.tx, 16.0, dt)
        self.y = damp(self.y, self.ty, 16.0, dt)

    def draw(self, target: pygame.Surface) -> None:
        glows = self.app.art.glows
        pulse = 0.85 + 0.15 * math.sin(self.t * 3.0)
        glows.draw(target, (255, 180, 70), self.x, self.y, 30 * pulse, 0.55)
        star_shape(target, self.x, self.y, 9 * pulse, STAR_GOLD)
        star_shape(target, self.x, self.y, 4.5 * pulse, (255, 244, 210))


@dataclass
class MenuItem:
    label: str
    on_select: Callable[[], None]
    enabled: bool = True
    detail: str = ""


class Menu:
    """Pionowe menu wyrównane do lewej. Klawiatura (strzałki/Enter) i mysz (najechanie/klik)."""

    def __init__(self, app: App, items: list[MenuItem], x: int, y: int, size: int = 34, spacing: int = 54) -> None:
        self.app = app
        self.items = items
        self.x, self.y = x, y
        self.size, self.spacing = size, spacing
        self.index = next((i for i, it in enumerate(items) if it.enabled), 0)
        self.cursor = StarCursor(app)
        self.offsets = [0.0] * len(items)
        self._rects: list[pygame.Rect] = []
        self._place_cursor(snap=True)

    def _item_pos(self, i: int) -> tuple[int, int]:
        return self.x, self.y + i * self.spacing

    def _place_cursor(self, snap: bool = False) -> None:
        x, y = self._item_pos(self.index)
        self.cursor.move_to(x - 26, y + self.size * 0.62, snap)

    def _step(self, direction: int) -> None:
        n = len(self.items)
        for _ in range(n):
            self.index = (self.index + direction) % n
            if self.items[self.index].enabled:
                break
        self.app.audio.play("ui_move")
        self._place_cursor()

    def update(self, dt: float, inp: Input) -> None:
        if inp.pressed(Action.UP):
            self._step(-1)
        elif inp.pressed(Action.DOWN):
            self._step(1)
        for i, rect in enumerate(self._rects):
            if self.items[i].enabled and rect.collidepoint(inp.mouse_pos) and inp.mouse_active:
                if i != self.index:
                    self.index = i
                    self.app.audio.play("ui_move", 0.6)
                    self._place_cursor()
                if inp.mouse_clicked(MOUSE_LEFT):
                    self._activate()
                    return
        if inp.pressed(Action.CONFIRM):
            self._activate()
        for i in range(len(self.items)):
            self.offsets[i] = damp(self.offsets[i], 14.0 if i == self.index else 0.0, 14.0, dt)
        self.cursor.update(dt)

    def _activate(self) -> None:
        item = self.items[self.index]
        if item.enabled:
            self.app.audio.play("ui_select")
            item.on_select()

    def draw(self, target: pygame.Surface, alpha: int = 255) -> None:
        fonts = self.app.fonts
        self._rects = []
        for i, item in enumerate(self.items):
            x, y = self._item_pos(i)
            selected = i == self.index
            color = SNOW if selected else MUTED if item.enabled else (78, 86, 120)
            rect = fonts.draw(target, item.label, self.size, color, (x + self.offsets[i], y), alpha=alpha)
            if item.detail and selected:
                fonts.draw(target, item.detail, 17, MUTED, (rect.right + 18, y + self.size * 0.36), role="body", alpha=alpha)
            self._rects.append(rect.inflate(60, 12))
        self.cursor.draw(target)


class Toast:
    """Krótki komunikat na dole ekranu (podpowiedzi, informacje o zdarzeniach)."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.text = ""
        self.t = 0.0
        self.duration = 0.0

    def show(self, text: str, duration: float = 3.2) -> None:
        self.text, self.t, self.duration = text, 0.0, duration

    def update(self, dt: float) -> None:
        if self.text:
            self.t += dt
            if self.t >= self.duration:
                self.text = ""

    def draw(self, target: pygame.Surface, y: int) -> None:
        if not self.text:
            return
        fade = min(1.0, self.t / 0.25, (self.duration - self.t) / 0.4)
        fonts = self.app.fonts
        w, h = fonts.size(self.text, 20, "body")
        cx = target.get_width() // 2
        rect = pygame.Rect(0, 0, w + 44, h + 22)
        rect.midtop = (cx, int(y + (1 - fade) * 10))
        panel(target, rect, alpha=int(190 * fade), radius=rect.h // 2, border=int(40 * fade))
        fonts.draw(target, self.text, 20, SNOW, (cx, rect.y + 10), role="body", align="center", shadow=False, alpha=int(255 * fade))


def sprite_icon(app: App, key: str, height_px: float) -> pygame.Surface:
    """Ikona UI z banku sprite'ów, przeskalowana do zadanej wysokości w pikselach."""
    base = app.art.bank.base(key)
    height_m = base.surface.get_height() / base.ppm
    return app.art.bank.get(key, height_px / height_m)
