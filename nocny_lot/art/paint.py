"""Narzędzia do proceduralnego rysowania sprite'ów w metrach, z supersamplingiem.

Rysujemy na powierzchni SUPERSAMPLE razy większej i skalujemy w dół przez smoothscale,
co daje gładkie krawędzie bez osobnych funkcji antyaliasingu.

pygame.draw: https://pyga.me/docs/ref/draw.html
transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
"""
from __future__ import annotations

import math

import pygame

from nocny_lot.config import BASE_PPM, SUPERSAMPLE

Color = tuple[int, ...]
Point = tuple[float, float]


class Painter:
    """Płótno w metrach. Oś y rośnie w dół, tak jak na ekranie."""

    def __init__(
        self,
        width_m: float,
        height_m: float,
        ppm: float = BASE_PPM,
        emissive: bool = False,
        bg: Color = (180, 190, 230, 0),
    ) -> None:
        self.ppm = ppm
        self.k = ppm * SUPERSAMPLE
        self.width_m, self.height_m = width_m, height_m
        size = (max(2, math.ceil(width_m * self.k)), max(2, math.ceil(height_m * self.k)))
        self.emissive = emissive
        if emissive:
            self.surf = pygame.Surface(size)
            self.surf.fill((0, 0, 0))
        else:
            self.surf = pygame.Surface(size, pygame.SRCALPHA)
            # Przezroczyste tło w średnim kolorze zamiast czerni ogranicza ciemne obwódki
            # po skalowaniu (smoothscale uśrednia także piksele z alfą 0).
            self.surf.fill(bg)

    # --- konwersja ------------------------------------------------------------
    def p(self, x: float, y: float) -> tuple[float, float]:
        return x * self.k, y * self.k

    def m(self, v: float) -> int:
        return max(1, round(v * self.k))

    # --- prymitywy ------------------------------------------------------------
    def poly(self, color: Color, points: list[Point]) -> None:
        pygame.draw.polygon(self.surf, color, [self.p(x, y) for x, y in points])

    def rect(self, color: Color, x: float, y: float, w: float, h: float, radius: float = 0.0) -> None:
        r = pygame.Rect(round(x * self.k), round(y * self.k), max(1, round(w * self.k)), max(1, round(h * self.k)))
        pygame.draw.rect(self.surf, color, r, border_radius=round(radius * self.k) if radius else 0)

    def circle(self, color: Color, x: float, y: float, r: float) -> None:
        pygame.draw.circle(self.surf, color, self.p(x, y), max(1.0, r * self.k))

    def ellipse(self, color: Color, x: float, y: float, w: float, h: float, width: float = 0.0) -> None:
        r = pygame.Rect(round(x * self.k), round(y * self.k), max(1, round(w * self.k)), max(1, round(h * self.k)))
        pygame.draw.ellipse(self.surf, color, r, self.m(width) if width else 0)

    def line(self, color: Color, a: Point, b: Point, width: float) -> None:
        pygame.draw.line(self.surf, color, self.p(*a), self.p(*b), self.m(width))

    def polyline(self, color: Color, points: list[Point], width: float) -> None:
        pygame.draw.lines(self.surf, color, False, [self.p(x, y) for x, y in points], self.m(width))
        for x, y in points:  # zaokrąglone łączenia odcinków
            pygame.draw.circle(self.surf, color, self.p(x, y), self.m(width) / 2)

    def arc(self, color: Color, cx: float, cy: float, r: float, start: float, end: float, width: float) -> None:
        steps = max(6, int(abs(end - start) * 10))
        pts = [(cx + math.cos(start + (end - start) * i / steps) * r, cy + math.sin(start + (end - start) * i / steps) * r) for i in range(steps + 1)]
        self.polyline(color, pts, width)

    # --- wynik ----------------------------------------------------------------
    def finish(self, bloom: float = 0.0) -> pygame.Surface:
        size = (max(1, round(self.surf.get_width() / SUPERSAMPLE)), max(1, round(self.surf.get_height() / SUPERSAMPLE)))
        out = pygame.transform.smoothscale(self.surf, size)
        if self.emissive:
            out = out.convert()
            if bloom > 0.0:
                out = add_bloom(out, bloom)
            return out
        return out.convert_alpha()


def add_bloom(surface: pygame.Surface, strength: float = 1.0, spread: int = 10) -> pygame.Surface:
    """Tani bloom: zmniejsz, powiększ (rozmycie), dodaj addytywnie do oryginału."""
    w, h = surface.get_size()
    small = pygame.transform.smoothscale(surface, (max(1, w // spread), max(1, h // spread)))
    blurred = pygame.transform.smoothscale(small, (w, h))
    if strength < 1.0:
        k = int(255 * strength)
        blurred.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    out = surface.copy()
    out.blit(blurred, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    out.blit(blurred, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return out


def vertical_gradient(width: int, height: int, stops: list[tuple[float, tuple[int, int, int]]]) -> pygame.Surface:
    """Gradient pionowy: pasek 1 px skalowany do docelowego rozmiaru (szybkie i gładkie)."""
    strip = pygame.Surface((1, max(2, height)))
    for y in range(strip.get_height()):
        t = y / (strip.get_height() - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                strip.set_at((0, y), tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3)))
                break
    return pygame.transform.scale(strip, (width, height)).convert()


def shade(color: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in color)  # type: ignore[return-value]


def mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))  # type: ignore[return-value]


def star_points(cx: float, cy: float, outer: float, inner: float, points: int = 5, rotation: float = -math.pi / 2) -> list[Point]:
    pts: list[Point] = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = rotation + i * math.pi / points
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts
