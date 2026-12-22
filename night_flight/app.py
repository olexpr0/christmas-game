"""Application: window (Direct3D renderer through SDL), asset loading and the main game loop.

SCALED mode creates an SDL renderer, which on Windows draws through Direct3D 11. The game computes every
frame at a fixed 1280x720 resolution and the GPU scales it to the window or to full screen.
"""
from __future__ import annotations

import os

# SDL hints have to be set before the window is initialized.
os.environ.setdefault("SDL_RENDER_DRIVER", "direct3d11")
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from night_flight.art.library import ArtLibrary
from night_flight.art.paint import star_points
from night_flight.art.palette import VILLAGE
from night_flight.audio.manager import AudioManager
from night_flight.config import FPS, INK, MAX_DT, MUTED, SCREEN_H, SCREEN_SIZE, SCREEN_W, SNOW, STAR_GOLD, TITLE
from night_flight.core.fonts import Typography
from night_flight.core.input import Input
from night_flight.core.save import SaveData
from night_flight.core.scene import SceneManager
from night_flight.gameplay.upgrades import SleighStats, stats_for
from night_flight.ui.widgets import pill_bar


class App:
    def __init__(self) -> None:
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        self.save = SaveData.load()
        self.screen = self._create_display(self.save.settings.fullscreen)
        pygame.display.set_caption(TITLE)
        pygame.display.set_icon(self._window_icon())
        self.clock = pygame.time.Clock()
        self.fonts = Typography()
        self.input = Input()
        self.scenes = SceneManager()
        self.time = 0.0
        self.running = True
        self.audio = AudioManager(self.save.settings.music_volume, self.save.settings.sfx_volume)
        self._boot()

    # --- window ---------------------------------------------------------------
    @staticmethod
    def _create_display(fullscreen: bool) -> pygame.Surface:
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
        try:
            return pygame.display.set_mode(SCREEN_SIZE, flags, vsync=1)
        except pygame.error:
            return pygame.display.set_mode(SCREEN_SIZE, flags)

    @staticmethod
    def _window_icon() -> pygame.Surface:
        icon = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.circle(icon, (*INK, 255), (16, 16), 16)
        pygame.draw.polygon(icon, STAR_GOLD, star_points(16, 17, 12, 5))
        return icon

    def toggle_fullscreen(self) -> None:
        pygame.display.toggle_fullscreen()
        self.save.settings.fullscreen = not self.save.settings.fullscreen
        self.save.save()

    # --- loading ------------------------------------------------------------------
    def _boot(self) -> None:
        self._loading(0.02, "Tuning the bells")
        self.audio.load(lambda p: self._loading(0.05 + p * 0.55, "Tuning the bells"))
        self._loading(0.65, "Packing snowballs and painting houses")
        self.art = ArtLibrary()
        self.art.use_palette(VILLAGE, roads=True)
        self._loading(1.0, "Ready")
        from night_flight.scenes.title import TitleScene  # imported here because scenes need a ready application

        self.scenes.switch(TitleScene(self), instant=True)

    def _loading(self, progress: float, label: str) -> None:
        """Loading screen, drawn directly because the game loop is not running yet."""
        pygame.event.pump()
        s = self.screen
        s.fill(INK)
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        pygame.draw.polygon(s, STAR_GOLD, star_points(cx, cy - 70, 20, 8))
        self.fonts.draw(s, TITLE, 64, SNOW, (cx, cy - 30), align="center", shadow=False)
        pill_bar(s, (cx - 160, cy + 62, 320, 4), progress, STAR_GOLD, track_alpha=40)
        self.fonts.draw(s, label, 18, MUTED, (cx, cy + 78), role="body", align="center", shadow=False)
        pygame.display.flip()

    def show_card(self, title: str, subtitle: str) -> None:
        """A single frame with a title card (for example while a night is being built)."""
        s = self.screen
        s.fill(INK)
        cx = SCREEN_W // 2
        self.fonts.draw(s, title, 56, SNOW, (cx, SCREEN_H // 2 - 50), align="center", shadow=False)
        self.fonts.draw(s, subtitle, 20, MUTED, (cx, SCREEN_H // 2 + 22), role="body", align="center", shadow=False)
        pygame.display.flip()

    # --- services for scenes ---------------------------------------------------
    @property
    def stats(self) -> SleighStats:
        return stats_for(self.save.upgrades)

    def apply_settings(self) -> None:
        st = self.save.settings
        self.audio.set_volumes(st.music_volume, st.sfx_volume)
        self.save.save()

    def quit(self) -> None:
        self.running = False

    # --- loop ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, MAX_DT)
            self.time += dt
            self.input.begin_frame(self.time)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                self.input.process(event)
            self.scenes.update(dt)
            self.scenes.draw(self.screen)
            if self.save.settings.show_fps:
                self.fonts.draw(self.screen, f"{self.clock.get_fps():.0f} FPS", 14, MUTED, (SCREEN_W - 12, SCREEN_H - 22), role="body", align="right")
            pygame.display.flip()
        self.save.save()
        pygame.quit()
