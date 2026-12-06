"""Mapowanie klawiatury i myszy na akcje gry.

Zdarzenia klawiatury: https://pyga.me/docs/ref/key.html
Zdarzenia myszy: https://pyga.me/docs/ref/mouse.html
"""
from __future__ import annotations

from enum import Enum, auto

import pygame


class Action(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    THROW = auto()
    SNOWBALL = auto()
    BOOST = auto()
    CONFIRM = auto()
    BACK = auto()
    PAUSE = auto()
    CAMERA = auto()


BINDINGS: dict[Action, tuple[int, ...]] = {
    Action.UP: (pygame.K_w, pygame.K_UP),
    Action.DOWN: (pygame.K_s, pygame.K_DOWN),
    Action.LEFT: (pygame.K_a, pygame.K_LEFT),
    Action.RIGHT: (pygame.K_d, pygame.K_RIGHT),
    Action.THROW: (pygame.K_SPACE, pygame.K_j),
    Action.SNOWBALL: (pygame.K_f, pygame.K_k),
    Action.BOOST: (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_l),
    Action.CONFIRM: (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE),
    Action.BACK: (pygame.K_ESCAPE, pygame.K_BACKSPACE),
    Action.PAUSE: (pygame.K_ESCAPE, pygame.K_p),
    Action.CAMERA: (pygame.K_v, pygame.K_c),
}

MOUSE_LEFT = 1
MOUSE_RIGHT = 3
MOUSE_IDLE_TIMEOUT = 1.6  # po tylu sekundach bez ruchu celowanie wraca do klawiatury


class Input:
    """Stan wejścia odświeżany raz na klatkę: przytrzymane, wciśnięte i puszczone akcje."""

    def __init__(self) -> None:
        self._held: set[int] = set()
        self._pressed: set[int] = set()
        self._mouse_held: set[int] = set()
        self._mouse_pressed: set[int] = set()
        self.mouse_pos: tuple[int, int] = (0, 0)
        self.wheel = 0
        self._time = 0.0
        self._mouse_moved_at = -100.0

    def begin_frame(self, now: float) -> None:
        self._time = now
        self._pressed.clear()
        self._mouse_pressed.clear()
        self.wheel = 0

    def process(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._held.add(event.key)
            self._pressed.add(event.key)
        elif event.type == pygame.KEYUP:
            self._held.discard(event.key)
        elif event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            self._mouse_moved_at = self._time
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_pos = event.pos
            self._mouse_held.add(event.button)
            self._mouse_pressed.add(event.button)
            self._mouse_moved_at = self._time
        elif event.type == pygame.MOUSEBUTTONUP:
            self._mouse_held.discard(event.button)
        elif event.type == pygame.MOUSEWHEEL:
            self.wheel += event.y
        elif event.type == pygame.WINDOWFOCUSLOST:
            # Bez tego klawisz trzymany podczas alt-tab "zawiesza się" jako wciśnięty.
            self._held.clear()
            self._mouse_held.clear()

    def held(self, action: Action) -> bool:
        return any(key in self._held for key in BINDINGS[action])

    def pressed(self, action: Action) -> bool:
        return any(key in self._pressed for key in BINDINGS[action])

    def key_pressed(self, key: int) -> bool:
        return key in self._pressed

    def mouse_clicked(self, button: int = MOUSE_LEFT) -> bool:
        return button in self._mouse_pressed

    def mouse_held(self, button: int = MOUSE_LEFT) -> bool:
        return button in self._mouse_held

    @property
    def mouse_active(self) -> bool:
        return self._time - self._mouse_moved_at < MOUSE_IDLE_TIMEOUT

    def axis_x(self) -> float:
        return float(self.held(Action.RIGHT)) - float(self.held(Action.LEFT))

    def axis_y(self) -> float:
        return float(self.held(Action.UP)) - float(self.held(Action.DOWN))
