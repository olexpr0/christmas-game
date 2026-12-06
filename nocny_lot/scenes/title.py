"""Ekran tytułowy: prawdziwy lot w tle (silnik w trybie demo) i menu prowadzone gwiazdką.

transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
"""
from __future__ import annotations

import pygame

from nocny_lot.config import INK, MUTED, SCREEN_H, SCREEN_W, SNOW, VERSION
from nocny_lot.core.easing import ease_out_cubic
from nocny_lot.core.scene import Scene
from nocny_lot.gameplay.upgrades import SleighStats
from nocny_lot.ui.widgets import Menu, MenuItem
from nocny_lot.world.nights import ENDLESS, NIGHTS
from nocny_lot.world.world import Controls, World


def side_shade(width: int, strength: int = 215) -> pygame.Surface:
    """Pionowe przyciemnienie od lewej krawędzi, żeby tekst był czytelny na żywym tle."""
    strip = pygame.Surface((64, 1), pygame.SRCALPHA)
    for x in range(64):
        k = 1.0 - x / 63
        strip.set_at((x, 0), (*INK, int(strength * k ** 1.6)))
    return pygame.transform.smoothscale(strip, (width, SCREEN_H))


class TitleScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.world: World | None = None
        self.t = 0.0
        self.shade = side_shade(780)
        self.menu = Menu(app, [
            MenuItem("Leć", self._play, detail="wybierz noc"),
            MenuItem("Bez końca", self._endless, detail=f"rekord {app.save.endless_best}" if app.save.endless_best else "lot aż do upadku"),
            MenuItem("Warsztat elfów", self._workshop, detail=f"{app.save.stars} gwiazdek"),
            MenuItem("Sterowanie", self._help),
            MenuItem("Ustawienia", self._settings),
            MenuItem("Wyjdź", app.quit),
        ], x=104, y=360, size=32, spacing=50)

    def enter(self) -> None:
        if self.world is None:
            self.world = World(self.app.art, NIGHTS[0], SleighStats(), seed=7, demo=True)
        self.app.audio.play_music("menu")

    # --- nawigacja ----------------------------------------------------------------
    def _play(self) -> None:
        from nocny_lot.scenes.map import MapScene

        self.app.scenes.switch(MapScene(self.app))

    def _endless(self) -> None:
        from nocny_lot.scenes.play import PlayScene

        self.app.scenes.switch(PlayScene(self.app, ENDLESS))

    def _workshop(self) -> None:
        from nocny_lot.scenes.workshop import WorkshopScene

        self.app.scenes.switch(WorkshopScene(self.app, lambda: TitleScene(self.app)))

    def _help(self) -> None:
        from nocny_lot.scenes.help import HelpScene

        self.app.scenes.switch(HelpScene(self.app, lambda: self))

    def _settings(self) -> None:
        from nocny_lot.scenes.settings import SettingsScene

        self.app.scenes.switch(SettingsScene(self.app, lambda: self))

    # --- pętla ----------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.t += dt
        self.world.update(dt, Controls())
        self.world.drain_events()
        if self.t > 0.7:
            self.menu.update(dt, self.app.input)

    def draw(self, surface: pygame.Surface) -> None:
        self.world.draw(surface)
        surface.blit(self.shade, (0, 0))
        fonts = self.app.fonts
        # Jedna zaplanowana sekwencja wejścia: tytuł wznosi się, potem pojawia się menu.
        k = ease_out_cubic(self.t / 1.3)
        alpha = int(255 * k)
        fonts.draw(surface, "Nocny lot", 96, SNOW, (96, 150 + (1 - k) * 24), alpha=alpha)
        fonts.draw(surface, "Wigilijna dostawa nad uśpionym światem", 22, MUTED, (102, 262 + (1 - k) * 16), role="body", alpha=alpha)
        if self.t > 0.7:
            menu_alpha = int(255 * ease_out_cubic((self.t - 0.7) / 0.6))
            self.menu.draw(surface, alpha=menu_alpha)
        fonts.draw(surface, f"wersja {VERSION}", 14, (90, 100, 150), (SCREEN_W - 20, SCREEN_H - 26), role="body", align="right", shadow=False)
