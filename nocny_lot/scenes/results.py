"""Podsumowanie nocy: liczby wjeżdżają kolejno, gwiazdki oceny zapalają się z dźwiękiem.

transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
pygame.Rect: https://pyga.me/docs/ref/rect.html
"""
from __future__ import annotations

import pygame

from nocny_lot.config import CUTOUT_RED, FIR_GREEN, INK, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from nocny_lot.core.easing import ease_out_back, ease_out_cubic
from nocny_lot.core.scene import Scene
from nocny_lot.gameplay.session import Session
from nocny_lot.ui.widgets import Menu, MenuItem, panel, star_shape
from nocny_lot.world.nights import NIGHTS, NightDef

ROW_DELAY = 0.22
ROW_START = 0.5


def _blurred(snapshot: pygame.Surface) -> pygame.Surface:
    """Rozmyta i przyciemniona ostatnia klatka lotu jako tło."""
    small = pygame.transform.smoothscale(snapshot, (SCREEN_W // 10, SCREEN_H // 10))
    out = pygame.transform.smoothscale(small, (SCREEN_W, SCREEN_H))
    veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    veil.fill((*INK, 150))
    out.blit(veil, (0, 0))
    return out


def _fmt(value: int) -> str:
    return f"{value:,}".replace(",", " ")


class ResultsScene(Scene):
    def __init__(self, app, night: NightDef, session: Session, outcome: str, won: bool, reward: int, record: bool, snapshot: pygame.Surface) -> None:
        super().__init__(app)
        self.night, self.session, self.outcome = night, session, outcome
        self.won, self.reward, self.record = won, reward, record
        self.background = _blurred(snapshot)
        self.t = 0.0
        self.rating = session.rating(won, night.boss) if not night.endless else 0
        self.stars_lit = 0
        self.rows = self._rows()
        self.menu = Menu(app, self._actions(), x=SCREEN_W - 420, y=SCREEN_H - 260, size=28, spacing=46)

    def _rows(self) -> list[tuple[str, str]]:
        s = self.session
        rows = []
        if self.night.endless:
            rows.append(("Dystans", f"{s.distance / 1000:.2f} km".replace(".", ",")))
        else:
            rows.append(("Prezenty doręczone", f"{s.deliveries} z {s.target}"))
        rows += [
            ("Idealne rzuty", str(s.perfects)),
            ("Najdłuższa seria", str(s.best_combo)),
            ("Zestrzelone śnieżkami", str(s.knockdowns)),
            ("Gwiazdki do warsztatu", f"+{self.reward}"),
        ]
        return rows

    def _actions(self) -> list[MenuItem]:
        items: list[MenuItem] = []
        idx = self.night.index
        if self.won and 0 <= idx < len(NIGHTS) - 1:
            items.append(MenuItem("Następna noc", lambda: self._play(NIGHTS[idx + 1])))
        items.append(MenuItem("Leć jeszcze raz", lambda: self._play(self.night)))
        items.append(MenuItem("Warsztat elfów", self._workshop))
        items.append(MenuItem("Mapa nocy" if not self.night.endless else "Menu główne", self._back))
        return items

    def _play(self, night: NightDef) -> None:
        from nocny_lot.scenes.play import PlayScene

        self.app.scenes.switch(PlayScene(self.app, night))

    def _workshop(self) -> None:
        from nocny_lot.scenes.workshop import WorkshopScene

        self.app.scenes.switch(WorkshopScene(self.app, self._back_scene))

    def _back_scene(self) -> Scene:
        from nocny_lot.scenes.map import MapScene
        from nocny_lot.scenes.title import TitleScene

        return TitleScene(self.app) if self.night.endless else MapScene(self.app)

    def _back(self) -> None:
        self.app.scenes.switch(self._back_scene())

    def enter(self) -> None:
        self.app.audio.play_music("menu", 2500)

    def update(self, dt: float) -> None:
        self.t += dt
        stars_time = ROW_START + len(self.rows) * ROW_DELAY + 0.3
        while self.stars_lit < self.rating and self.t > stars_time + self.stars_lit * 0.35:
            self.stars_lit += 1
            self.app.audio.play(f"combo_{min(5, self.stars_lit + 1)}", 0.8)
        if self.t > 0.8:
            self.menu.update(dt, self.app.input)

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        fonts = self.app.fonts
        rect = pygame.Rect(80, 90, 620, SCREEN_H - 180)
        panel(surface, rect)
        x, y = rect.x + 40, rect.y + 36
        title, color = self._headline()
        fonts.draw(surface, self.night.name if not self.night.endless else "Bez końca", 18, MUTED, (x, y), role="body")
        fonts.draw(surface, title, 44, color, (x, y + 24))
        k = ease_out_cubic((self.t - 0.2) / 0.6)
        score = int(self.session.score * k)
        fonts.draw(surface, _fmt(score), 64, SNOW, (x, y + 86))
        if self.record and self.t > 1.0:
            fonts.draw(surface, "Nowy rekord", 18, STAR_GOLD, (x + 4, y + 158), role="body")
        for i, (label, value) in enumerate(self.rows):
            appear = ease_out_cubic((self.t - ROW_START - i * ROW_DELAY) / 0.35)
            if appear <= 0:
                continue
            ry = y + 196 + i * 40
            alpha = int(255 * appear)
            fonts.draw(surface, label, 20, MUTED, (x + (1 - appear) * 20, ry), role="body", alpha=alpha, shadow=False)
            fonts.draw(surface, value, 24, SNOW, (rect.right - 40, ry - 2), align="right", alpha=alpha, shadow=False)
        if not self.night.endless and self.won:
            for i in range(3):
                lit = i < self.stars_lit
                sx = rect.right - 150 + i * 46
                scale = 1.0
                if lit:
                    lit_at = ROW_START + len(self.rows) * ROW_DELAY + 0.3 + i * 0.35
                    scale = ease_out_back(min(1.0, (self.t - lit_at) / 0.3))
                    self.app.art.glows.draw(surface, (255, 180, 70), sx, y + 60, 34 * scale, 0.6)
                star_shape(surface, sx, y + 60, 17 * scale if lit else 15, STAR_GOLD if lit else (90, 98, 136), filled=lit)
        if self.t > 0.8:
            self.menu.draw(surface, alpha=int(255 * ease_out_cubic((self.t - 0.8) / 0.5)))

    def _headline(self) -> tuple[str, tuple[int, int, int]]:
        if self.night.endless:
            return "Koniec lotu", SNOW
        if self.won:
            return ("Krampus pokonany" if self.outcome == "boss_down" else "Noc przetrwana"), FIR_GREEN
        if self.outcome == "crashed":
            return "Sanie rozbite", CUTOUT_RED
        return "Świt nadszedł za wcześnie", STAR_GOLD
