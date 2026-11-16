"""Mapa nocy: trasa lotu z węzłami-rozetami inspirowanymi łowickimi wycinankami.

Wycinanki łowickie (motyw zdobniczy): https://pl.wikipedia.org/wiki/Wycinanka
"""
from __future__ import annotations

import math

import pygame

from nocny_lot.art.palette import PALETTES
from nocny_lot.art.sky import GroundRenderer, SkyRenderer
from nocny_lot.config import CUTOUT_RED, FIR_GREEN, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from nocny_lot.core.camera import Camera
from nocny_lot.core.easing import damp, ease_out_back
from nocny_lot.core.input import MOUSE_LEFT, Action
from nocny_lot.core.scene import Scene
from nocny_lot.ui.widgets import StarCursor, keycap, panel, star_shape
from nocny_lot.world.nights import NIGHTS, NightDef

Color = tuple[int, int, int]
ROUTE_Y = 300


def paint_rosette(radius: int, colors: tuple[Color, Color, Color], locked: bool) -> pygame.Surface:
    """Symetryczna rozeta: 12 płatków, 8 liści i środek, rysowana z supersamplingiem."""
    ss = 3
    r = radius * ss
    size = r * 2 + 4
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    if locked:
        colors = ((88, 96, 130), (70, 78, 112), (110, 118, 150))
    outer, middle, inner = colors
    for i in range(12):
        a = i * math.tau / 12
        px, py = c + math.cos(a) * r * 0.72, c + math.sin(a) * r * 0.72
        tip = (c + math.cos(a) * r * 0.98, c + math.sin(a) * r * 0.98)
        side = a + math.pi / 2
        w = r * 0.16
        pygame.draw.polygon(surf, outer if i % 2 == 0 else middle, [
            (px + math.cos(side) * w, py + math.sin(side) * w), tip,
            (px - math.cos(side) * w, py - math.sin(side) * w), (c + math.cos(a) * r * 0.45, c + math.sin(a) * r * 0.45),
        ])
    for i in range(8):
        a = i * math.tau / 8 + math.pi / 8
        tip = (c + math.cos(a) * r * 0.62, c + math.sin(a) * r * 0.62)
        side = a + math.pi / 2
        pygame.draw.polygon(surf, inner, [(c + math.cos(side) * r * 0.14, c + math.sin(side) * r * 0.14), tip, (c - math.cos(side) * r * 0.14, c - math.sin(side) * r * 0.14)])
    pygame.draw.circle(surf, outer, (c, c), r * 0.3)
    pygame.draw.circle(surf, (250, 244, 228), (c, c), r * 0.2)
    pygame.draw.circle(surf, middle, (c, c), r * 0.1)
    return pygame.transform.smoothscale(surf, (size // ss, size // ss))


NIGHT_COLORS: tuple[tuple[Color, Color, Color], ...] = (
    (CUTOUT_RED, FIR_GREEN, STAR_GOLD),
    ((140, 96, 220), CUTOUT_RED, STAR_GOLD),
    ((120, 200, 240), (240, 246, 255), (80, 140, 220)),
    ((255, 84, 196), (96, 236, 255), STAR_GOLD),
    (FIR_GREEN, (90, 170, 255), (190, 110, 255)),
    (CUTOUT_RED, (40, 20, 30), (255, 140, 90)),
)


def _format_score(value: int) -> str:
    return f"{value:,}".replace(",", " ")


class MapScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        save = app.save
        self.index = min(save.unlocked, len(NIGHTS)) - 1
        self.prev_index = self.index
        self.fade = 1.0
        self.t = 0.0
        self.backgrounds = [self._background(n) for n in NIGHTS]
        xs = [150 + i * (SCREEN_W - 300) / (len(NIGHTS) - 1) for i in range(len(NIGHTS))]
        self.nodes = [(x, ROUTE_Y + math.sin(i * 1.3) * 26) for i, x in enumerate(xs)]
        self.rosettes = [
            (paint_rosette(30, NIGHT_COLORS[i], i >= save.unlocked), paint_rosette(42, NIGHT_COLORS[i], i >= save.unlocked))
            for i in range(len(NIGHTS))
        ]
        self.scales = [1.0] * len(NIGHTS)
        self.cursor = StarCursor(app)
        self._place_cursor(snap=True)

    def _background(self, night: NightDef) -> pygame.Surface:
        palette = PALETTES[night.palette]
        surf = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        cam = Camera()
        cam.y = 24.0
        cam.x = -180.0  # przesuwa księżyc w prawo, poza nagłówek
        SkyRenderer(palette, self.app.art.glows, seed=night.index + 3).draw(surf, cam, 1.0)
        GroundRenderer(palette, self.app.art.glows, roads=False).draw(surf, cam)
        return surf

    def enter(self) -> None:
        self.app.audio.play_music("menu")

    def _place_cursor(self, snap: bool = False) -> None:
        x, y = self.nodes[self.index]
        self.cursor.move_to(x, y - 62, snap)

    def _select(self, index: int) -> None:
        if index == self.index:
            return
        self.prev_index = self.index
        self.index = index
        self.fade = 0.0
        self.app.audio.play("ui_move")
        self._place_cursor()

    def _fly(self) -> None:
        if self.index >= self.app.save.unlocked:
            self.app.audio.play("deny")
            return
        from nocny_lot.scenes.play import PlayScene

        self.app.audio.play("ui_select")
        self.app.scenes.switch(PlayScene(self.app, NIGHTS[self.index]))

    def update(self, dt: float) -> None:
        self.t += dt
        inp = self.app.input
        if inp.pressed(Action.LEFT):
            self._select(max(0, self.index - 1))
        elif inp.pressed(Action.RIGHT):
            self._select(min(len(NIGHTS) - 1, self.index + 1))
        for i, (x, y) in enumerate(self.nodes):
            if inp.mouse_active and math.hypot(inp.mouse_pos[0] - x, inp.mouse_pos[1] - y) < 44:
                self._select(i)
                if inp.mouse_clicked(MOUSE_LEFT):
                    self._fly()
        if inp.pressed(Action.CONFIRM):
            self._fly()
        elif inp.pressed(Action.BACK):
            from nocny_lot.scenes.title import TitleScene

            self.app.audio.play("ui_back")
            self.app.scenes.switch(TitleScene(self.app))
        self.fade = min(1.0, self.fade + dt * 3.0)
        for i in range(len(self.scales)):
            self.scales[i] = damp(self.scales[i], 1.0 if i == self.index else 0.0, 12.0, dt)
        self.cursor.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.backgrounds[self.prev_index], (0, 0))
        if self.fade < 1.0:
            bg = self.backgrounds[self.index]
            bg.set_alpha(int(255 * self.fade))
            surface.blit(bg, (0, 0))
            bg.set_alpha(None)
        else:
            surface.blit(self.backgrounds[self.index], (0, 0))
        fonts = self.app.fonts
        fonts.draw(surface, "Wybierz noc", 44, SNOW, (64, 44))
        fonts.draw(surface, "Każda noc to inna trasa. Doręcz prezenty, zanim wstanie słońce.", 19, MUTED, (66, 104), role="body")
        self._draw_route(surface)
        self._draw_info(surface)

    def _draw_route(self, surface: pygame.Surface) -> None:
        save = self.app.save
        glows = self.app.art.glows
        # Kropkowana trasa lotu między węzłami
        for i in range(len(self.nodes) - 1):
            (x0, y0), (x1, y1) = self.nodes[i], self.nodes[i + 1]
            done = i + 1 < save.unlocked
            for k in range(1, 14):
                t = k / 14
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t - math.sin(t * math.pi) * 18
                pygame.draw.circle(surface, STAR_GOLD if done else (120, 130, 170), (x, y), 2.4 if done else 1.8)
        for i, (x, y) in enumerate(self.nodes):
            small, big = self.rosettes[i]
            k = ease_out_back(self.scales[i]) if self.scales[i] > 0.01 else 0.0
            if i == self.index:
                glows.draw(surface, (255, 190, 90) if i < save.unlocked else (120, 130, 170), x, y, 70, 0.45)
            img = big if k > 0.5 else small
            surface.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))
            label_color = SNOW if i == self.index else MUTED
            self.app.fonts.draw(surface, f"Noc {i + 1}", 17, label_color, (x, y + 52), align="center")
            rating = save.ratings[i]
            for s in range(3):
                star_shape(surface, x - 16 + s * 16, y + 84, 6, STAR_GOLD if s < rating else (90, 98, 136), filled=s < rating)
        self.cursor.draw(surface)

    def _draw_info(self, surface: pygame.Surface) -> None:
        night = NIGHTS[self.index]
        save = self.app.save
        fonts = self.app.fonts
        rect = pygame.Rect(64, SCREEN_H - 250, SCREEN_W - 128, 200)
        panel(surface, rect)
        x, y = rect.x + 32, rect.y + 26
        fonts.draw(surface, night.name, 40, SNOW, (x, y))
        fonts.draw(surface, night.tagline, 19, MUTED, (x + 2, y + 54), role="body", shadow=False)
        locked = self.index >= save.unlocked
        facts = [
            ("Cel", f"{night.target} prezentów"),
            ("Trasa", f"{night.length / 1000:.1f} km".replace(".", ",")),
            ("Uwaga na", ", ".join(night.hazards)),
            ("Rekord", _format_score(save.best_scores[self.index]) if save.best_scores[self.index] else "brak"),
        ]
        fx = x
        for label, value in facts:
            fonts.draw(surface, label, 15, MUTED, (fx, y + 100), role="body", shadow=False)
            r = fonts.draw(surface, value, 22, SNOW, (fx, y + 120), shadow=False)
            fx = max(fx + 170, r.right + 44)
        hx = rect.right - 32
        if locked:
            fonts.draw(surface, "Ukończ poprzednią noc, żeby tu polecieć", 18, MUTED, (hx, y + 8), role="body", align="right", shadow=False)
        else:
            w = fonts.size("leć", 18, "body")[0]
            fonts.draw(surface, "leć", 18, MUTED, (hx, y + 14), role="body", align="right", shadow=False)
            keycap(self.app, surface, "Enter", hx - w - 92, y + 6)
