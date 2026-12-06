"""Ustawienia: głośność, pełny ekran, wstrząsy ekranu, licznik FPS i widok kamery.

pygame.draw.rect i circle: https://pyga.me/docs/ref/draw.html
pygame.Rect.collidepoint: https://pyga.me/docs/ref/rect.html#pygame.Rect.collidepoint
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

from nocny_lot.config import INK, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from nocny_lot.core.easing import damp
from nocny_lot.core.input import MOUSE_LEFT, Action
from nocny_lot.core.scene import Scene
from nocny_lot.ui.widgets import StarCursor, keycap, panel, pill_bar

ROW_H = 64
X, Y = 120, 170


@dataclass
class Option:
    label: str
    kind: str  # "slider" | "toggle"
    attr: str


OPTIONS = (
    Option("Muzyka", "slider", "music_volume"),
    Option("Efekty dźwiękowe", "slider", "sfx_volume"),
    Option("Pełny ekran", "toggle", "fullscreen"),
    Option("Wstrząsy ekranu", "toggle", "screen_shake"),
    Option("Licznik klatek", "toggle", "show_fps"),
    Option("Widok z pierwszej osoby", "toggle", "first_person"),
)


class SettingsScene(Scene):
    def __init__(self, app, back: Callable[[], Scene]) -> None:
        super().__init__(app)
        self.back = back
        self.index = 0
        self.cursor = StarCursor(app)
        self.highlight = float(self._row_y(0))
        self.cursor.move_to(X - 28, self._row_y(0) + ROW_H / 2, snap=True)

    @staticmethod
    def _row_y(i: int) -> int:
        return Y + i * (ROW_H + 8)

    def _adjust(self, direction: int) -> None:
        option = OPTIONS[self.index]
        st = self.app.save.settings
        if option.kind == "slider":
            value = round(min(1.0, max(0.0, getattr(st, option.attr) + direction * 0.1)), 2)
            setattr(st, option.attr, value)
            self.app.apply_settings()
            self.app.audio.play("ui_move")
        else:
            if option.attr == "fullscreen":
                self.app.toggle_fullscreen()
            else:
                setattr(st, option.attr, not getattr(st, option.attr))
                self.app.apply_settings()
            self.app.audio.play("ui_select")

    def update(self, dt: float) -> None:
        inp = self.app.input
        if inp.pressed(Action.UP):
            self.index = (self.index - 1) % len(OPTIONS)
            self.app.audio.play("ui_move")
        elif inp.pressed(Action.DOWN):
            self.index = (self.index + 1) % len(OPTIONS)
            self.app.audio.play("ui_move")
        elif inp.pressed(Action.LEFT):
            self._adjust(-1)
        elif inp.pressed(Action.RIGHT):
            self._adjust(1)
        elif inp.pressed(Action.CONFIRM):
            self._adjust(1 if OPTIONS[self.index].kind == "toggle" else 0)
        elif inp.pressed(Action.BACK):
            self.app.save.save()
            self.app.audio.play("ui_back")
            self.app.scenes.switch(self.back())
        for i in range(len(OPTIONS)):
            rect = pygame.Rect(X - 16, self._row_y(i), 760, ROW_H)
            if inp.mouse_active and rect.collidepoint(inp.mouse_pos):
                self.index = i
                if inp.mouse_clicked(MOUSE_LEFT):
                    option = OPTIONS[i]
                    if option.kind == "slider":
                        bar_x = X + 400
                        value = min(1.0, max(0.0, (inp.mouse_pos[0] - bar_x) / 300))
                        setattr(self.app.save.settings, option.attr, round(value, 2))
                        self.app.apply_settings()
                    else:
                        self._adjust(1)
        self.highlight = damp(self.highlight, self._row_y(self.index), 16.0, dt)
        self.cursor.move_to(X - 28, self._row_y(self.index) + ROW_H / 2)
        self.cursor.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(INK)
        fonts = self.app.fonts
        st = self.app.save.settings
        fonts.draw(surface, "Ustawienia", 44, SNOW, (X - 16, 60))
        fonts.draw(surface, "Zmiany zapisują się od razu.", 19, MUTED, (X - 14, 118), role="body")
        panel(surface, (X - 16, self.highlight, 760, ROW_H), alpha=150, radius=14, border=48, color=(36, 48, 100))
        for i, option in enumerate(OPTIONS):
            y = self._row_y(i)
            selected = i == self.index
            fonts.draw(surface, option.label, 26, SNOW if selected else MUTED, (X + 8, y + 16))
            value = getattr(st, option.attr)
            if option.kind == "slider":
                pill_bar(surface, (X + 400, y + 28, 300, 8), value, STAR_GOLD)
                fonts.draw(surface, f"{int(value * 100)}%", 20, SNOW, (X + 724, y + 20), align="right")
            else:
                self._toggle(surface, X + 640, y + 18, bool(value))
        self.cursor.draw(surface)
        fx, fy = X - 16, SCREEN_H - 66
        w = keycap(self.app, surface, "Strzałki", fx, fy)
        r = fonts.draw(surface, "zmień", 17, MUTED, (fx + w + 10, fy + 6), role="body", shadow=False)
        w2 = keycap(self.app, surface, "Esc", r.right + 28, fy)
        fonts.draw(surface, "wróć", 17, MUTED, (r.right + 38 + w2, fy + 6), role="body", shadow=False)
        fonts.draw(surface, "F11 przełącza pełny ekran w każdej chwili", 15, MUTED, (SCREEN_W - 40, fy + 8), role="body", align="right", shadow=False)

    @staticmethod
    def _toggle(surface: pygame.Surface, x: int, y: int, on: bool) -> None:
        rect = pygame.Rect(x, y, 56, 28)
        pygame.draw.rect(surface, STAR_GOLD if on else (60, 70, 110), rect, border_radius=14)
        knob_x = rect.right - 14 if on else rect.x + 14
        pygame.draw.circle(surface, INK if on else SNOW, (knob_x, rect.centery), 10)
