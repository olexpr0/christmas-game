"""Generowane numpy sprite'y poświaty, rysowane addytywnie.

Poświata to zwykła powierzchnia RGB (bez alfy) z czarnym tłem. Mieszanie BLEND_RGB_ADD
dodaje kolor, a czarne piksele nic nie zmieniają, więc nie trzeba sortować ani mieszać alfy.

surfarray: https://pyga.me/docs/ref/surfarray.html
numpy.ogrid: https://numpy.org/doc/stable/reference/generated/numpy.ogrid.html
bisect: https://docs.python.org/3/library/bisect.html
"""
from __future__ import annotations

import bisect
from collections import OrderedDict

import numpy as np
import pygame

Color = tuple[int, int, int]

MAX_RADIUS = 160
GLOW_PIXEL_BUDGET = 12_000_000  # ok. 48 MB; powyżej usuwamy najdawniej używane poświaty (LRU)


def _radius_steps() -> list[int]:
    """Małe promienie co 1 px, większe co ok. 6%: miękkiej poświaty i tak nie widać dokładniej."""
    steps, r = [], 1
    while r < MAX_RADIUS:
        steps.append(r)
        r = max(r + 1, round(r * 1.06))
    steps.append(MAX_RADIUS)
    return steps


RADII = _radius_steps()


def radial_glow(radius: int, color: Color, falloff: float = 2.2, core: float = 0.0) -> pygame.Surface:
    """Okrągła poświata o promieniu `radius` px. `core` dodaje jasny środek."""
    radius = max(1, int(radius))
    size = radius * 2 + 1
    yy, xx = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    dist = np.sqrt(xx * xx + yy * yy) / radius
    intensity = np.clip(1.0 - dist, 0.0, 1.0) ** falloff
    if core > 0.0:
        intensity = np.clip(intensity + core * np.clip(1.0 - dist * 4.0, 0.0, 1.0) ** 2, 0.0, 1.0)
    rgb = np.empty((size, size, 3), dtype=np.uint8)
    for i in range(3):
        rgb[..., i] = (intensity * color[i]).astype(np.uint8)
    # surfarray używa układu [x][y], więc transponujemy z [y][x].
    surf = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2))
    return surf.convert()


_COLUMN_BASE: dict[Color, pygame.Surface] = {}


def soft_column(width: int, height: int, color: Color) -> pygame.Surface:
    """Pionowa smuga światła (np. nad kominem), najjaśniejsza u dołu.

    Wzór liczymy raz (numpy) w małej rozdzielczości, a kolejne rozmiary to tylko smoothscale.
    """
    base = _COLUMN_BASE.get(color)
    if base is None:
        xs = np.linspace(-1.0, 1.0, 24)
        ys = np.linspace(0.0, 1.0, 128)
        intensity = (ys ** 1.4)[:, None] * (np.clip(1.0 - np.abs(xs), 0.0, 1.0) ** 1.6)[None, :]
        rgb = np.stack([(intensity * c).astype(np.uint8) for c in color], axis=-1)
        base = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2)).convert()
        _COLUMN_BASE[color] = base
    return pygame.transform.smoothscale(base, (max(2, width), max(2, height)))


class GlowCache:
    """Poświaty kwantowane po promieniu i jasności, tworzone przy pierwszym użyciu."""

    LEVELS = 6

    def __init__(self) -> None:
        self._cache: OrderedDict[tuple[Color, int, int], pygame.Surface] = OrderedDict()
        self._pixels = 0

    def get(self, color: Color, radius: float, brightness: float = 1.0) -> pygame.Surface:
        r = RADII[min(bisect.bisect_left(RADII, radius), len(RADII) - 1)]
        level = max(1, min(self.LEVELS, round(brightness * self.LEVELS)))
        key = (color, r, level)
        surf = self._cache.get(key)
        if surf is not None:
            self._cache.move_to_end(key)
            return surf
        k = level / self.LEVELS
        surf = radial_glow(r, (int(color[0] * k), int(color[1] * k), int(color[2] * k)))
        self._cache[key] = surf
        self._pixels += surf.get_width() * surf.get_height()
        while self._pixels > GLOW_PIXEL_BUDGET and len(self._cache) > 1:
            old = self._cache.popitem(last=False)[1]
            self._pixels -= old.get_width() * old.get_height()
        return surf

    def draw(self, target: pygame.Surface, color: Color, x: float, y: float, radius: float, brightness: float = 1.0) -> None:
        surf = self.get(color, radius, brightness)
        half = surf.get_width() // 2
        target.blit(surf, (int(x) - half, int(y) - half), special_flags=pygame.BLEND_RGB_ADD)
