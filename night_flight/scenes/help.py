"""Controls screen: keyboard (the whole game) and mouse (aiming and throwing)."""
from __future__ import annotations

from collections.abc import Callable

import pygame

from night_flight.config import INK, MUTED, SCREEN_H, SNOW, STAR_GOLD
from night_flight.core.input import MOUSE_LEFT, Action
from night_flight.core.scene import Scene
from night_flight.ui.widgets import keycap, panel

KEYBOARD = (
    (("W", "A", "S", "D"), "fly up, left, down and right (or use the arrows)"),
    (("Space",), "throw a gift at the aiming ring"),
    (("F",), "throw a snowball at the nearest target ahead"),
    (("Shift",), "reindeer boost"),
    (("V",), "switch between chase and first-person view"),
    (("Esc",), "pause"),
    (("F11",), "full screen"),
)
MOUSE = (
    ("Move", "gifts and snowballs aim at the cursor"),
    ("Left button", "throw a gift at the chimney nearest the cursor"),
    ("Right button", "throw a snowball in that direction"),
)
TIPS = (
    "Golden light above a chimney: this house is waiting. The others are already asleep.",
    "Golden brackets around a chimney: the throw is sure to hit. The arrow shows the nearest waiting house.",
    "A streak of hits without a miss raises the score multiplier up to ×5.",
    "Red sacks refill your gifts, gingerbread hearts repair the sleigh.",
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
        fonts.draw(surface, "Controls", 44, SNOW, (80, 50))
        fonts.draw(surface, "The whole game works with the keyboard alone. The mouse helps you aim precisely.", 19, MUTED, (82, 108), role="body")

        panel(surface, (64, 160, 640, 400))
        fonts.draw(surface, "Keyboard", 24, STAR_GOLD, (96, 182))
        y = 228
        for keys, text in KEYBOARD:
            x = 96
            for key in keys:
                x += keycap(self.app, surface, key, x, y) + 6
            fonts.draw(surface, text, 17, SNOW, (max(x + 10, 290), y + 6), role="body", shadow=False)
            y += 46

        panel(surface, (728, 160, 488, 400))
        fonts.draw(surface, "Mouse", 24, STAR_GOLD, (760, 182))
        y = 232
        for label, text in MOUSE:
            fonts.draw(surface, label, 20, SNOW, (760, y))
            fonts.draw(surface, text, 16, MUTED, (760, y + 28), role="body", shadow=False)
            y += 80

        y = 584
        for tip in TIPS:
            fonts.draw(surface, tip, 16, MUTED, (82, y), role="body", shadow=False)
            y += 24
        fonts.draw(surface, "Esc or Enter: back", 15, MUTED, (1196, SCREEN_H - 34), role="body", align="right", shadow=False)
