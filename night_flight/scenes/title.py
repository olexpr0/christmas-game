"""Title screen: a real flight in the background (the engine in demo mode) and a menu led by a star."""
from __future__ import annotations

import pygame

from night_flight.config import INK, MUTED, SCREEN_H, SCREEN_W, SNOW, TITLE, VERSION
from night_flight.core.easing import ease_out_cubic
from night_flight.core.scene import Scene
from night_flight.gameplay.upgrades import SleighStats
from night_flight.ui.widgets import Menu, MenuItem
from night_flight.world.nights import ENDLESS, NIGHTS
from night_flight.world.world import Controls, World


def side_shade(width: int, strength: int = 215) -> pygame.Surface:
    """Darkening that fades from the left edge, so text stays readable over a live background."""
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
            MenuItem("Fly", self._play, detail="choose a night"),
            MenuItem("Endless", self._endless, detail=f"best score {app.save.endless_best:,}" if app.save.endless_best else "fly until you crash"),
            MenuItem("Elf workshop", self._workshop, detail=f"{app.save.stars} stars"),
            MenuItem("Controls", self._help),
            MenuItem("Settings", self._settings),
            MenuItem("Quit", app.quit),
        ], x=104, y=360, size=32, spacing=50)

    def enter(self) -> None:
        if self.world is None:
            self.world = World(self.app.art, NIGHTS[0], SleighStats(), seed=7, demo=True)
        self.app.audio.play_music("menu")

    # --- navigation ---------------------------------------------------------------
    def _play(self) -> None:
        from night_flight.scenes.map import MapScene

        self.app.scenes.switch(MapScene(self.app))

    def _endless(self) -> None:
        from night_flight.scenes.play import PlayScene

        self.app.scenes.switch(PlayScene(self.app, ENDLESS))

    def _workshop(self) -> None:
        from night_flight.scenes.workshop import WorkshopScene

        self.app.scenes.switch(WorkshopScene(self.app, lambda: TitleScene(self.app)))

    def _help(self) -> None:
        from night_flight.scenes.help import HelpScene

        self.app.scenes.switch(HelpScene(self.app, lambda: self))

    def _settings(self) -> None:
        from night_flight.scenes.settings import SettingsScene

        self.app.scenes.switch(SettingsScene(self.app, lambda: self))

    # --- loop -----------------------------------------------------------------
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
        # One planned entrance sequence: the title rises, then the menu appears.
        k = ease_out_cubic(self.t / 1.3)
        alpha = int(255 * k)
        fonts.draw(surface, TITLE, 96, SNOW, (96, 150 + (1 - k) * 24), alpha=alpha)
        fonts.draw(surface, "A Christmas Eve delivery over a sleeping world", 22, MUTED, (102, 262 + (1 - k) * 16), role="body", alpha=alpha)
        if self.t > 0.7:
            menu_alpha = int(255 * ease_out_cubic((self.t - 0.7) / 0.6))
            self.menu.draw(surface, alpha=menu_alpha)
        fonts.draw(surface, f"version {VERSION}", 14, (90, 100, 150), (SCREEN_W - 20, SCREEN_H - 26), role="body", align="right", shadow=False)
