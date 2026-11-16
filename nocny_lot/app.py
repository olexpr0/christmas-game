"""Aplikacja: okno (renderer Direct3D przez SDL), ładowanie zasobów i główna pętla gry.

Tryb SCALED tworzy renderer SDL, który na Windows rysuje przez Direct3D 11. Gra liczy klatkę
w stałej rozdzielczości 1280x720, a GPU skaluje ją do okna lub pełnego ekranu.
pygame.display.set_mode: https://pyga.me/docs/ref/display.html#pygame.display.set_mode
Wskazówka SDL_RENDER_DRIVER: https://wiki.libsdl.org/SDL2/SDL_HINT_RENDER_DRIVER
Wskazówka SDL_RENDER_SCALE_QUALITY: https://wiki.libsdl.org/SDL2/SDL_HINT_RENDER_SCALE_QUALITY
"""
from __future__ import annotations

import os

# Wskazówki SDL muszą być ustawione przed inicjalizacją okna.
os.environ.setdefault("SDL_RENDER_DRIVER", "direct3d11")
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from nocny_lot.art.library import ArtLibrary  # noqa: E402
from nocny_lot.art.paint import star_points  # noqa: E402
from nocny_lot.art.palette import VILLAGE  # noqa: E402
from nocny_lot.audio.manager import AudioManager  # noqa: E402
from nocny_lot.config import FPS, INK, MAX_DT, MUTED, SCREEN_H, SCREEN_SIZE, SCREEN_W, SNOW, STAR_GOLD, TITLE  # noqa: E402
from nocny_lot.core.fonts import Typography  # noqa: E402
from nocny_lot.core.input import Input  # noqa: E402
from nocny_lot.core.save import SaveData  # noqa: E402
from nocny_lot.core.scene import SceneManager  # noqa: E402
from nocny_lot.gameplay.upgrades import SleighStats, stats_for  # noqa: E402
from nocny_lot.ui.widgets import pill_bar  # noqa: E402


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

    # --- okno -----------------------------------------------------------------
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

    # --- ładowanie ----------------------------------------------------------------
    def _boot(self) -> None:
        self._loading(0.02, "Stroimy dzwonki")
        self.audio.load(lambda p: self._loading(0.05 + p * 0.55, "Stroimy dzwonki"))
        self._loading(0.65, "Lepimy śnieżki i malujemy domy")
        self.art = ArtLibrary()
        self.art.use_palette(VILLAGE, roads=True)
        self._loading(1.0, "Gotowe")
        from nocny_lot.scenes.title import TitleScene  # import tu, bo sceny korzystają z gotowej aplikacji

        self.scenes.switch(TitleScene(self), instant=True)

    def _loading(self, progress: float, label: str) -> None:
        """Ekran ładowania rysowany bezpośrednio (pętla gry jeszcze nie działa)."""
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
        """Pojedyncza klatka z planszą tytułową (np. podczas budowania nocy)."""
        s = self.screen
        s.fill(INK)
        cx = SCREEN_W // 2
        self.fonts.draw(s, title, 56, SNOW, (cx, SCREEN_H // 2 - 50), align="center", shadow=False)
        self.fonts.draw(s, subtitle, 20, MUTED, (cx, SCREEN_H // 2 + 22), role="body", align="center", shadow=False)
        pygame.display.flip()

    # --- usługi dla scen -------------------------------------------------------
    @property
    def stats(self) -> SleighStats:
        return stats_for(self.save.upgrades)

    def apply_settings(self) -> None:
        st = self.save.settings
        self.audio.set_volumes(st.music_volume, st.sfx_volume)
        self.save.save()

    def quit(self) -> None:
        self.running = False

    # --- pętla -----------------------------------------------------------------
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
