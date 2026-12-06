"""Sterowanie: klawiatura (pełna obsługa) i mysz (celowanie i rzuty).

pygame.Surface.blit: https://pyga.me/docs/ref/surface.html#pygame.Surface.blit
"""
from __future__ import annotations

from collections.abc import Callable

import pygame

from nocny_lot.config import INK, MUTED, SCREEN_H, SNOW, STAR_GOLD
from nocny_lot.core.input import MOUSE_LEFT, Action
from nocny_lot.core.scene import Scene
from nocny_lot.ui.widgets import keycap, panel

KEYBOARD = (
    (("W", "A", "S", "D"), "lot w górę, w lewo, w dół i w prawo (albo strzałki)"),
    (("Spacja",), "rzut prezentem w miejsce pierścienia celownika"),
    (("F",), "śnieżka w najbliższy cel przed saniami"),
    (("Shift",), "przyspieszenie reniferów"),
    (("V",), "widok zza sań albo z pierwszej osoby"),
    (("Esc",), "pauza"),
    (("F11",), "pełny ekran"),
)
MOUSE = (
    ("Ruch myszy", "celownik prezentów i śnieżek idzie za kursorem"),
    ("Lewy przycisk", "rzut prezentem w komin najbliżej kursora"),
    ("Prawy przycisk", "śnieżka we wskazanym kierunku"),
)
TIPS = (
    "Złote światło nad kominem: ten dom czeka. Pozostałe już śpią.",
    "Złote klamry wokół komina: rzut na pewno trafi. Strzałka pokazuje najbliższy czekający dom.",
    "Seria trafień bez pudła podnosi mnożnik punktów aż do ×5.",
    "Czerwone worki uzupełniają prezenty, piernikowe serca naprawiają sanie.",
)


class HelpScene(Scene):
    def __init__(self, app, back: Callable[[], Scene]) -> None:
        super().__init__(app)
        self.back = back

    def update(self, dt: float) -> None:
        inp = self.app.input
        if inp.pressed(Action.BACK) or inp.pressed(Action.CONFIRM) or inp.mouse_clicked(MOUSE_LEFT):
            self.app.audio.play("ui_back")
            self.app.scenes.switch(self.back())

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(INK)
        fonts = self.app.fonts
        fonts.draw(surface, "Sterowanie", 44, SNOW, (80, 50))
        fonts.draw(surface, "Cała gra działa na samej klawiaturze. Mysz pomaga precyzyjnie celować.", 19, MUTED, (82, 108), role="body")

        panel(surface, (64, 160, 640, 400))
        fonts.draw(surface, "Klawiatura", 24, STAR_GOLD, (96, 182))
        y = 228
        for keys, text in KEYBOARD:
            x = 96
            for key in keys:
                x += keycap(self.app, surface, key, x, y) + 6
            fonts.draw(surface, text, 17, SNOW, (max(x + 10, 290), y + 6), role="body", shadow=False)
            y += 46

        panel(surface, (728, 160, 488, 400))
        fonts.draw(surface, "Mysz", 24, STAR_GOLD, (760, 182))
        y = 232
        for label, text in MOUSE:
            fonts.draw(surface, label, 20, SNOW, (760, y))
            fonts.draw(surface, text, 16, MUTED, (760, y + 28), role="body", shadow=False)
            y += 80

        y = 584
        for tip in TIPS:
            fonts.draw(surface, tip, 16, MUTED, (82, y), role="body", shadow=False)
            y += 24
        fonts.draw(surface, "Esc albo Enter: wróć", 15, MUTED, (1196, SCREEN_H - 34), role="body", align="right", shadow=False)
