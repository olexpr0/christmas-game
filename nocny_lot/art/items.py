"""Przedmioty i efekty: gwiazdki, prezenty, piernikowe serca, worki, węgiel, chmury, pioruny.

transform.rotozoom: https://pyga.me/docs/ref/transform.html#pygame.transform.rotozoom
surfarray.pixels_alpha: https://pyga.me/docs/ref/surfarray.html#pygame.surfarray.pixels_alpha
numpy.mgrid: https://numpy.org/doc/stable/reference/generated/numpy.mgrid.html
"""
from __future__ import annotations

import math
import random

import pygame

from nocny_lot.art.paint import Painter, shade, star_points

Color = tuple[int, int, int]

GIFT_COLORS: tuple[tuple[Color, Color], ...] = (
    ((226, 52, 78), (255, 214, 110)),
    ((46, 170, 128), (250, 240, 230)),
    ((90, 120, 230), (255, 201, 74)),
    ((240, 240, 250), (226, 52, 78)),
)
STAR_SPIN_FRAMES = 10
GIFT_TUMBLE_FRAMES = 8


def paint_star(spin: float) -> tuple[pygame.Surface, pygame.Surface]:
    """Gwiazdka obrócona wokół osi pionowej (spin 0..1), sprite bazowy i poświata."""
    ppm = 64.0
    size = 1.6
    base = Painter(size, size, ppm, bg=(255, 200, 80, 0))
    glow = Painter(size * 1.6, size * 1.6, ppm, emissive=True)
    squash = max(0.12, abs(math.cos(spin * math.pi)))
    c = size / 2

    def squeeze(points: list[tuple[float, float]], ox: float) -> list[tuple[float, float]]:
        return [(ox + (x - ox) * squash, y) for x, y in points]

    outer = squeeze(star_points(c, c + 0.04, 0.72, 0.3), c)
    inner = squeeze(star_points(c, c + 0.04, 0.48, 0.2), c)
    base.poly((214, 140, 30), outer)
    base.poly((255, 206, 84), inner)
    base.poly((255, 240, 180), squeeze([(c, c - 0.5), (c + 0.1, c), (c, c + 0.1), (c - 0.12, c - 0.05)], c))
    gc = size * 0.8
    glow.circle((34, 24, 8), gc, gc, 0.62)
    glow.poly((150, 104, 34), squeeze(star_points(gc, gc + 0.04, 0.66, 0.28), gc))
    return base.finish(), glow.finish(bloom=0.5)


def paint_gift(color_index: int) -> list[pygame.Surface]:
    """Prezent widziany lekko z góry i jego klatki koziołkowania."""
    ppm = 70.0
    box, ribbon = GIFT_COLORS[color_index % len(GIFT_COLORS)]
    p = Painter(1.4, 1.4, ppm, bg=(*box, 0))
    p.poly(shade(box, 1.25), [(0.25, 0.55), (0.6, 0.38), (1.15, 0.55), (0.8, 0.72)])   # wieko
    p.poly(box, [(0.25, 0.55), (0.8, 0.72), (0.8, 1.2), (0.25, 1.02)])                  # front
    p.poly(shade(box, 0.7), [(0.8, 0.72), (1.15, 0.55), (1.15, 1.03), (0.8, 1.2)])       # bok
    p.line(ribbon, (0.52, 0.64), (0.52, 1.12), 0.09)
    p.line(ribbon, (0.42, 0.47), (0.98, 0.64), 0.08)
    p.line(shade(ribbon, 0.8), (0.97, 0.64), (0.97, 1.12), 0.08)
    p.ellipse(ribbon, 0.42, 0.32, 0.28, 0.2)
    p.ellipse(ribbon, 0.68, 0.34, 0.28, 0.2)
    p.circle(shade(ribbon, 0.8), 0.68, 0.46, 0.06)
    surf = p.finish()
    return [pygame.transform.rotozoom(surf, i * 360 / GIFT_TUMBLE_FRAMES, 1.0) for i in range(GIFT_TUMBLE_FRAMES)]


def paint_heart() -> tuple[pygame.Surface, pygame.Surface]:
    """Piernikowe serce z lukrem (pierniki toruńskie)."""
    ppm = 60.0
    s = 1.6
    base = Painter(s, s, ppm, bg=(170, 100, 60, 0))
    glow = Painter(s * 2, s * 2, ppm, emissive=True)

    def heart(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
        pts = []
        for i in range(40):
            t = i / 40 * math.tau
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((cx + x * r / 17, cy - y * r / 17))
        return pts

    base.poly((150, 82, 44), heart(s / 2, s / 2 + 0.05, 0.72))
    base.poly((182, 108, 60), heart(s / 2, s / 2 + 0.02, 0.6))
    icing = heart(s / 2, s / 2 + 0.02, 0.5)
    base.polyline((250, 246, 240), [*icing, icing[0]], 0.06)
    base.circle((226, 52, 78), s / 2, s / 2 - 0.02, 0.12)
    glow.circle((110, 50, 30), s, s, 0.9)
    return base.finish(), glow.finish(bloom=0.8)


def paint_sack() -> tuple[pygame.Surface, pygame.Surface]:
    ppm = 56.0
    w, h = 1.8, 2.0
    base = Painter(w, h, ppm, bg=(200, 40, 60, 0))
    glow = Painter(w * 1.6, h * 1.6, ppm, emissive=True)
    base.ellipse((180, 30, 52), 0.15, 0.6, 1.5, 1.35)
    base.ellipse((214, 50, 72), 0.35, 0.75, 0.7, 0.8)
    base.poly((180, 30, 52), [(0.6, 0.7), (1.2, 0.7), (1.05, 0.3), (0.75, 0.3)])
    base.line((236, 184, 72), (0.62, 0.62), (1.18, 0.62), 0.12)
    base.rect((90, 200, 230), 0.72, 0.12, 0.36, 0.3, radius=0.05)
    glow.circle((120, 80, 30), w * 0.8, h * 0.8, 1.1)
    return base.finish(), glow.finish(bloom=0.6)


def paint_coal() -> tuple[pygame.Surface, pygame.Surface]:
    ppm = 60.0
    s = 1.4
    rng = random.Random(7)
    base = Painter(s, s, ppm, bg=(30, 26, 30, 0))
    glow = Painter(s * 1.8, s * 1.8, ppm, emissive=True)
    angles = [i * math.tau / 9 for i in range(9)]
    pts = [(s / 2 + math.cos(a) * 0.55 * (0.8 + rng.random() * 0.3), s / 2 + math.sin(a) * 0.5 * (0.8 + rng.random() * 0.3)) for a in angles]
    base.poly((26, 24, 30), pts)
    base.poly((60, 56, 66), [(s / 2 - 0.3, s / 2 - 0.25), (s / 2, s / 2 - 0.45), (s / 2 + 0.1, s / 2 - 0.15)])
    g = s * 0.9
    glow.circle((120, 30, 10), g, g, 0.95)
    for a in (0.3, 2.1, 4.0):
        glow.line((255, 120, 40), (g + math.cos(a) * 0.15, g + math.sin(a) * 0.15), (g + math.cos(a) * 0.45, g + math.sin(a) * 0.42), 0.07)
    return base.finish(), glow.finish(bloom=1.0)


def paint_snowball() -> tuple[pygame.Surface, pygame.Surface]:
    ppm = 64.0
    s = 0.9
    base = Painter(s, s, ppm, bg=(230, 240, 255, 0))
    glow = Painter(s * 2.2, s * 2.2, ppm, emissive=True)
    base.circle((190, 206, 240), s / 2, s / 2, 0.36)
    base.circle((246, 250, 255), s / 2 - 0.05, s / 2 - 0.06, 0.28)
    glow.circle((70, 110, 160), s * 1.1, s * 1.1, 0.8)
    return base.finish(), glow.finish(bloom=0.7)


def paint_storm_cloud(rng: random.Random) -> pygame.Surface:
    ppm = 14.0
    w, h = 18.0, 8.0
    p = Painter(w, h, ppm, bg=(60, 64, 90, 0))
    puffs = [(rng.uniform(2.5, w - 2.5), rng.uniform(3.5, 5.5), rng.uniform(1.8, 3.2)) for _ in range(11)]
    for x, y, r in puffs:
        p.circle((44, 48, 72), x, y + 0.6, r)
    for x, y, r in puffs:
        p.circle((70, 76, 108), x, y, r * 0.85)
    for x, y, r in puffs[:5]:
        p.circle((104, 110, 146), x - r * 0.2, y - r * 0.35, r * 0.45)
    return p.finish()


def paint_smoke(seed: int) -> pygame.Surface:
    """Smużka dymu z komina: kilka miękkich kłębów (gaussy) wzdłuż falującej linii.

    Gęstość liczymy w numpy i wpisujemy jako kanał alfa (surfarray.pixels_alpha):
    https://pyga.me/docs/ref/surfarray.html#pygame.surfarray.pixels_alpha
    """
    import numpy as np

    ppm = 22.0
    w_m, h_m = 3.0, 7.0
    w, h = int(w_m * ppm), int(h_m * ppm)
    rng = np.random.default_rng(seed)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    density = np.zeros((h, w))
    for i in range(9):
        t = i / 8  # 0 = u wylotu (dół), 1 = góra
        cy = h * (1 - t) - 4
        cx = w / 2 + np.sin(t * 3.1 + seed) * w * 0.18 * t + rng.uniform(-2, 2)
        r = (0.25 + 0.55 * t) * ppm
        density += np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * r * r)) * (1 - t) ** 0.8
    alpha = np.clip(density * 120, 0, 150).astype(np.uint8)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((196, 204, 230, 0))
    pygame.surfarray.pixels_alpha(surf)[:] = alpha.T
    return surf.convert_alpha()


def paint_bolt(rng: random.Random) -> pygame.Surface:
    """Piorun (warstwa świecąca) o wysokości 34 m."""
    ppm = 9.0
    w, h = 12.0, 34.0
    p = Painter(w, h, ppm, emissive=True)
    x, y = w / 2, 0.0
    pts = [(x, y)]
    while y < h - 1:
        y += rng.uniform(1.5, 3.5)
        x += rng.uniform(-1.6, 1.6)
        pts.append((max(1.0, min(w - 1.0, x)), min(h, y)))
        if rng.random() < 0.25:
            bx, by = pts[-1]
            p.polyline((120, 140, 255), [(bx, by), (bx + rng.uniform(-3, 3), by + rng.uniform(2, 5))], 0.25)
    p.polyline((150, 170, 255), pts, 0.9)
    p.polyline((255, 255, 255), pts, 0.35)
    return p.finish(bloom=1.0)
