"""Scenes and the scene manager, with a smooth fade through black between them."""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from night_flight.config import INK, SCREEN_SIZE
from night_flight.core.easing import ease_in_out_sine

if TYPE_CHECKING:
    from night_flight.app import App

FADE_OUT = 0.28
FADE_IN = 0.38


class Scene:
    """Base scene. Every game screen (menu, flight, workshop) inherits from this class."""

    def __init__(self, app: App) -> None:
        self.app = app

    def enter(self) -> None:
        """Called when the scene becomes active."""

    def exit(self) -> None:
        """Called when the scene stops being active."""

    def update(self, dt: float) -> None:
        raise NotImplementedError

    def draw(self, surface: pygame.Surface) -> None:
        raise NotImplementedError


class SceneManager:
    def __init__(self) -> None:
        self.current: Scene | None = None
        self._pending: Scene | None = None
        self._phase = "idle"  # idle | out | in
        self._t = 0.0
        self._veil = pygame.Surface(SCREEN_SIZE)
        self._veil.fill(INK)

    @property
    def transitioning(self) -> bool:
        return self._phase != "idle"

    def switch(self, scene: Scene, instant: bool = False) -> None:
        if instant or self.current is None:
            self._swap(scene)
            self._phase, self._t = "in", 0.0
            return
        if self._phase == "out":
            self._pending = scene
            return
        self._pending = scene
        self._phase, self._t = "out", 0.0

    def _swap(self, scene: Scene) -> None:
        if self.current is not None:
            self.current.exit()
        self.current = scene
        scene.enter()

    def update(self, dt: float) -> None:
        if self._phase == "out":
            self._t += dt
            if self._t >= FADE_OUT and self._pending is not None:
                self._swap(self._pending)
                self._pending = None
                self._phase, self._t = "in", 0.0
            return  # the scene stands still while it fades out
        if self._phase == "in":
            self._t += dt
            if self._t >= FADE_IN:
                self._phase = "idle"
        if self.current is not None:
            self.current.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.current is not None:
            self.current.draw(surface)
        if self._phase == "out":
            alpha = ease_in_out_sine(self._t / FADE_OUT)
        elif self._phase == "in":
            alpha = 1.0 - ease_in_out_sine(self._t / FADE_IN)
        else:
            return
        self._veil.set_alpha(int(255 * alpha))
        surface.blit(self._veil, (0, 0))
