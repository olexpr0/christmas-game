"""Procedural world props: houses, Christmas trees, towers.

Houses are drawn in a 3/4 view from above: the facade, the visible side and the roof slope.
The side is the one facing the camera, so every house has two variants (left and right),
which gives a convincing 2.5D parallax.
"""
from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from night_flight.art.paint import Painter, mix, shade, star_points
from night_flight.art.palette import NightPalette
from night_flight.config import BASE_PPM

Color = tuple[int, int, int]
YFunc = Callable[[float], float]  # height above the ground [m] -> y on the canvas

SIDE_W = 1.7   # visible depth of the house side [m]
RISE = 1.1     # how much the side rises towards the horizon [m]
LIGHT_COLORS: tuple[Color, ...] = ((255, 201, 74), (255, 84, 110), (96, 236, 255), (120, 255, 170))


@dataclass(slots=True)
class PropArt:
    base: pygame.Surface
    glow: pygame.Surface | None
    ppm: float
    anchor: tuple[float, float]
    width: float = 0.0
    height: float = 0.0
    chimney_dx: float = 0.0
    chimney_top: float = 0.0
    roof_top: float = 0.0


@dataclass(frozen=True, slots=True)
class HouseSpec:
    width: float
    wall_h: float
    roof_h: float
    wall: Color
    cols: int
    rows: int
    wreath: bool
    lights: bool
    attic: bool


def random_house_spec(rng: random.Random, palette: NightPalette) -> HouseSpec:
    width = rng.uniform(6.0, 8.6)
    wall_h = rng.uniform(4.0, 5.6)
    roof_h = rng.uniform(2.4, 3.6)
    return HouseSpec(
        width=width,
        wall_h=wall_h,
        roof_h=roof_h,
        wall=rng.choice(palette.walls),
        cols=max(2, int(width / 2.3)),
        rows=2 if wall_h > 4.7 else 1,
        wreath=rng.random() < 0.7,
        lights=rng.random() < 0.55,
        attic=roof_h > 2.9,
    )


def paint_house(spec: HouseSpec, side: int, palette: NightPalette, ppm: float = BASE_PPM) -> PropArt:
    w, wall_h, roof_h = spec.width, spec.wall_h, spec.roof_h
    total_w = w + SIDE_W + 0.8
    total_h = wall_h + roof_h + RISE + 2.6
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)

    x0 = (SIDE_W + 0.4) if side < 0 else 0.4
    mid = x0 + w / 2
    ground = total_h - 0.3

    def Y(y: float) -> float:
        return ground - y

    wall = spec.wall
    snow, snow_shade = palette.snow, palette.snow_shade
    edge_x = x0 + w if side > 0 else x0
    sw = SIDE_W * side

    # 1. Side of the house (in shadow, because the moonlight falls on the front).
    base.poly(shade(wall, 0.6), [(edge_x, Y(0)), (edge_x + sw, Y(0) - RISE), (edge_x + sw, Y(wall_h) - RISE), (edge_x, Y(wall_h))])
    # 2. Snow-covered roof slope descending towards the visible side.
    over = 0.35 * side
    base.poly(snow_shade, [
        (mid, Y(wall_h + roof_h)),
        (edge_x + over, Y(wall_h) + 0.15),
        (edge_x + over + sw, Y(wall_h) + 0.15 - RISE),
        (mid + sw, Y(wall_h + roof_h) - RISE),
    ])
    base.line(shade(wall, 0.45), (edge_x + over, Y(wall_h) + 0.2), (edge_x + over + sw, Y(wall_h) + 0.2 - RISE), 0.12)
    # 3. Facade with a plinth.
    base.rect(wall, x0, Y(wall_h), w, wall_h)
    base.rect(shade(wall, 0.82), x0, Y(0.55), w, 0.55)
    # 4. Gable (triangle) and the snowy roof trim.
    base.poly(shade(wall, 1.1), [(x0, Y(wall_h)), (mid, Y(wall_h + roof_h)), (x0 + w, Y(wall_h))])
    base.polyline(snow, [(x0 - 0.4, Y(wall_h) + 0.05), (mid, Y(wall_h + roof_h) - 0.22), (x0 + w + 0.4, Y(wall_h) + 0.05)], 0.42)
    for i in range(1, 7):  # icicles under the trim
        t = i / 7
        px = x0 - 0.4 + (w + 0.8) * t
        py = Y(wall_h) + 0.05 - (roof_h + 0.27) * (1 - abs(t - 0.5) * 2)
        base.poly(snow, [(px - 0.09, py + 0.15), (px + 0.09, py + 0.15), (px, py + 0.15 + 0.25 + (i % 3) * 0.12)])

    # 5. Windows and doors: glass on the base layer, light on the emissive layer.
    _paint_windows(base, glow, spec, palette, x0, w, Y)
    _paint_door(base, glow, spec, palette, mid, Y)

    # 6. Snowdrifts by the wall.
    for i in range(9):
        t = i / 8
        base.ellipse(snow, x0 - 0.6 + (w + 1.2) * t - 0.6, Y(0.35), 1.3, 0.75)

    # 7. Chimney on the slope, on the visible side.
    chim_dx, chim_top = _paint_chimney(base, spec, side, palette, mid, Y)

    # 8. Lights on the gable.
    if spec.lights:
        _paint_roof_lights(base, glow, spec, x0, Y)

    anchor = ((x0 + w / 2) / total_w, ground / total_h)
    return PropArt(
        base=base.finish(),
        glow=glow.finish(bloom=0.9),
        ppm=ppm,
        anchor=anchor,
        width=w,
        height=wall_h + roof_h,
        chimney_dx=chim_dx,
        chimney_top=chim_top,
        roof_top=wall_h + roof_h,
    )


def _paint_windows(base: Painter, glow: Painter, spec: HouseSpec, palette: NightPalette, x0: float, w: float, Y: YFunc) -> None:
    """Windows in one or two rows, some with Christmas trees, plus a small attic window."""
    wall_h, roof_h, mid = spec.wall_h, spec.roof_h, x0 + w / 2
    snow = palette.snow
    frame = shade(snow, 0.82)
    win_w, win_h = 0.95, 1.15
    row_ys = [wall_h * 0.58] if spec.rows == 1 else [wall_h * 0.33, wall_h * 0.74]
    for r, cy in enumerate(row_ys):
        for c in range(spec.cols):
            cx = x0 + w * (c + 0.5) / spec.cols
            if r == 0 and abs(cx - mid) < 1.0:
                continue
            wx, wy = cx - win_w / 2, Y(cy) - win_h / 2
            base.rect(frame, wx - 0.1, wy - 0.1, win_w + 0.2, win_h + 0.2, radius=0.06)
            base.rect(palette.window_glass, wx, wy, win_w, win_h)
            base.rect(snow, wx - 0.15, wy + win_h + 0.05, win_w + 0.3, 0.16)  # snow on the windowsill
            for gx, gy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                glow.rect(palette.window_warm, wx + gx * (win_w / 2 + 0.03), wy + gy * (win_h / 2 + 0.03), win_w / 2 - 0.03, win_h / 2 - 0.03)
            if (c + r * 2 + spec.cols) % 3 == 0:
                # Christmas tree in the window: a black shape on the light layer becomes a dark silhouette against the glow.
                tx, ty = cx, wy + win_h
                glow.poly((0, 0, 0), [(tx - 0.32, ty - 0.08), (tx, ty - 0.92), (tx + 0.32, ty - 0.08)])
                for k, col in enumerate(LIGHT_COLORS[:3]):
                    glow.circle(col, tx - 0.15 + k * 0.15, ty - 0.3 - (k % 2) * 0.22, 0.05)
            if r == 0:
                # A warm patch of window light on the snow in front of the house.
                glow.ellipse(shade(palette.window_warm, 0.2), cx - 1.0, Y(0) - 0.35, 2.0, 0.7)
    if spec.attic:
        ay = Y(wall_h + roof_h * 0.38)
        base.circle(frame, mid, ay, 0.5)
        base.circle(palette.window_glass, mid, ay, 0.38)
        glow.circle(mix(palette.window_warm, (255, 255, 255), 0.15), mid, ay, 0.34)


def _paint_door(base: Painter, glow: Painter, spec: HouseSpec, palette: NightPalette, door_x: float, Y: YFunc) -> None:
    """Door in the middle of the facade, with a wreath and warm light on the doorstep."""
    base.rect((64, 40, 44), door_x - 0.55, Y(2.0), 1.1, 2.0, radius=0.25)
    base.rect((44, 26, 32), door_x - 0.42, Y(1.85), 0.84, 1.85, radius=0.2)
    if spec.wreath:
        base.circle((36, 110, 76), door_x, Y(1.35), 0.32)
        base.circle((44, 26, 32), door_x, Y(1.35), 0.17)
        base.circle((226, 52, 76), door_x, Y(1.08), 0.09)
    glow.circle((140, 80, 30), door_x, Y(0.1), 0.6)
    glow.ellipse(shade(palette.window_warm, 0.24), door_x - 1.3, Y(0) - 0.3, 2.6, 0.8)


def _paint_chimney(base: Painter, spec: HouseSpec, side: int, palette: NightPalette, mid: float, Y: YFunc) -> tuple[float, float]:
    """Chimney on the roof slope. Returns its offset from the house center and the height of its mouth [m]."""
    w, wall_h, roof_h, wall, snow = spec.width, spec.wall_h, spec.roof_h, spec.wall, palette.snow
    chim_dx = side * w * 0.26 if side else w * 0.26
    cx = mid + chim_dx
    roof_y = wall_h + roof_h * (1 - abs(chim_dx) / (w / 2))
    chim_top = max(wall_h + roof_h + 0.6, roof_y + 1.5)
    cw = 0.95
    brick = mix((120, 58, 56), wall, 0.25)
    base.rect(brick, cx - cw / 2, Y(chim_top), cw, chim_top - roof_y + 0.4)
    base.rect(shade(brick, 0.7), cx + (cw / 2 - 0.22 if side >= 0 else -cw / 2), Y(chim_top), 0.22, chim_top - roof_y + 0.4)
    base.ellipse(snow, cx - cw / 2 - 0.15, Y(chim_top) - 0.22, cw + 0.3, 0.5)
    base.ellipse((24, 16, 22), cx - cw / 2 + 0.12, Y(chim_top) - 0.12, cw - 0.24, 0.24)
    return chim_dx, chim_top


def _paint_roof_lights(base: Painter, glow: Painter, spec: HouseSpec, x0: float, Y: YFunc) -> None:
    """Colored lights along the edges of the gable."""
    w, wall_h, roof_h = spec.width, spec.wall_h, spec.roof_h
    n = 13
    for i in range(n):
        t = i / (n - 1)
        px = x0 - 0.25 + (w + 0.5) * t
        py = Y(wall_h) + 0.25 - (roof_h + 0.05) * (1 - abs(t - 0.5) * 2)
        col = LIGHT_COLORS[i % len(LIGHT_COLORS)]
        base.circle(shade(col, 0.55), px, py, 0.1)
        glow.circle(col, px, py, 0.13)


def paint_tree(rng: random.Random, palette: NightPalette, lights: bool, ppm: float = BASE_PPM * 0.8) -> PropArt:
    h = rng.uniform(5.5, 9.5)
    w = h * rng.uniform(0.5, 0.6)
    total_w, total_h = w + 0.6, h + 1.0
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)
    cx = total_w / 2
    ground = total_h - 0.2
    pine = mix((22, 58, 62), palette.fog, 0.18)
    pine_dark = shade(pine, 0.7)

    base.rect((60, 40, 40), cx - 0.25, ground - 1.0, 0.5, 1.0)
    tiers = 4
    for i in range(tiers):
        t0 = i / tiers
        bottom = ground - 0.8 - (h - 0.8) * t0 * 0.92
        top = bottom - (h - 0.8) * 0.42
        half = (w / 2) * (1 - t0 * 0.62)
        base.poly(pine_dark, [(cx - half, bottom), (cx, top), (cx + half, bottom)])
        base.poly(pine, [(cx - half * 0.15, bottom - 0.1), (cx, top), (cx + half, bottom)])
        # Snow cap with a jagged lower edge.
        cap_y = top + (bottom - top) * 0.42
        cap_half = half * 0.42
        jag = [(cx - cap_half, cap_y)]
        for j in range(1, 6):
            jx = cx - cap_half + cap_half * 2 * j / 6
            jag.append((jx, cap_y + (0.22 if j % 2 else -0.05)))
        jag.append((cx + cap_half, cap_y))
        base.poly(palette.snow, [(cx, top), *jag])
        base.poly(palette.snow_shade, [
            (cx - half, bottom), (cx - half * 0.6, bottom - 0.25), (cx + half * 0.6, bottom - 0.25), (cx + half, bottom), (cx, bottom + 0.12),
        ])
        if lights:
            for _ in range(5):
                ly = rng.uniform(cap_y + 0.2, bottom - 0.25)
                spread = half * (ly - top) / (bottom - top) * 0.85
                lx = cx + rng.uniform(-spread, spread)
                col = rng.choice(LIGHT_COLORS)
                base.circle(shade(col, 0.6), lx, ly, 0.09)
                glow.circle(col, lx, ly, 0.12)
    if lights:
        tip_y = ground - 0.8 - (h - 0.8) * 0.69 - (h - 0.8) * 0.42 * (1 - 0.62 * 0.75) + 0.05
        tip_y = min(tip_y, ground - h + 0.6)
        base.poly((255, 201, 74), star_points(cx, tip_y, 0.42, 0.18))
        glow.poly((255, 190, 90), star_points(cx, tip_y, 0.42, 0.18))
    return PropArt(base.finish(), glow.finish(bloom=1.0) if lights else None, ppm, (0.5, ground / total_h), w, h)


# --- towers and obstacles --------------------------------------------------------

def paint_church(rng: random.Random, palette: NightPalette) -> PropArt:
    body_h = rng.uniform(13.0, 17.0)
    belfry_h = 4.0
    spire_h = rng.uniform(8.0, 11.0)
    w = 4.4
    h = body_h + belfry_h + spire_h
    ppm = 26.0
    total_w, total_h = w + 2.0, h + 2.2
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)
    cx = total_w / 2
    ground = total_h - 0.3
    stone = mix(palette.walls[0], (150, 150, 170), 0.35)

    base.rect(stone, cx - w / 2, ground - body_h, w, body_h)
    base.rect(shade(stone, 0.7), cx + w / 2 - 0.7, ground - body_h, 0.7, body_h)
    for i in range(3):  # narrow nave windows
        wy = ground - body_h * (0.25 + i * 0.25)
        base.rect(palette.window_glass, cx - 0.35, wy - 1.0, 0.7, 1.6, radius=0.35)
        glow.rect(shade(palette.window_warm, 0.8), cx - 0.28, wy - 0.92, 0.56, 1.45, radius=0.28)
    by = ground - body_h
    base.rect(shade(stone, 1.1), cx - w / 2 - 0.3, by - belfry_h, w + 0.6, belfry_h)
    base.rect(palette.snow, cx - w / 2 - 0.45, by - 0.25, w + 0.9, 0.35)
    base.circle(shade(stone, 0.6), cx, by - belfry_h * 0.55, 1.15)
    base.circle((244, 236, 210), cx, by - belfry_h * 0.55, 0.95)
    glow.circle((200, 180, 120), cx, by - belfry_h * 0.55, 0.9)
    base.line((40, 30, 40), (cx, by - belfry_h * 0.55), (cx, by - belfry_h * 0.55 - 0.7), 0.1)
    base.line((40, 30, 40), (cx, by - belfry_h * 0.55), (cx + 0.5, by - belfry_h * 0.55 + 0.1), 0.1)
    sy = by - belfry_h
    slate = (46, 52, 84)
    base.poly(slate, [(cx - w / 2 - 0.3, sy), (cx, sy - spire_h), (cx + w / 2 + 0.3, sy)])
    base.poly(shade(slate, 0.7), [(cx, sy - spire_h), (cx + w / 2 + 0.3, sy), (cx + 0.6, sy)])
    base.polyline(palette.snow, [(cx - w / 2 - 0.4, sy + 0.05), (cx, sy - spire_h + 0.1)], 0.3)
    base.rect(palette.snow, cx - w / 2 - 0.45, sy - 0.2, w + 0.9, 0.3)
    base.poly((255, 201, 74), star_points(cx, sy - spire_h - 0.7, 0.75, 0.3))
    glow.poly((255, 190, 80), star_points(cx, sy - spire_h - 0.7, 0.75, 0.3))
    return PropArt(base.finish(), glow.finish(bloom=1.0), ppm, (0.5, ground / total_h), w, h)


def paint_skyscraper(rng: random.Random, palette: NightPalette) -> PropArt:
    w = rng.uniform(9.0, 14.0)
    h = rng.uniform(40.0, 70.0)
    ppm = min(24.0, 1500.0 / h)
    total_w, total_h = w + 1.5, h + 7.0
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)
    x0 = 0.75
    ground = total_h - 0.2
    glass_top, glass_bottom = (34, 22, 70), (18, 14, 44)
    bands = 8
    for i in range(bands):
        t = i / bands
        base.rect(mix(glass_top, glass_bottom, t), x0, ground - h + h * t, w, h / bands + 0.05)
    base.rect(shade(glass_bottom, 0.7), x0 + w - 1.4, ground - h, 1.4, h)
    neon = palette.neon or ((96, 236, 255), (255, 84, 196))
    lit_color = rng.choice(neon)
    cols = int(w / 1.6)
    rows = int(h / 1.9)
    for r in range(rows):
        for c in range(cols):
            wx = x0 + 0.5 + c * (w - 1.0) / cols
            wy = ground - h + 1.2 + r * (h - 2.0) / rows
            base.rect((44, 36, 86), wx, wy, 0.8, 1.0)
            if rng.random() < 0.38:
                col = lit_color if rng.random() < 0.6 else palette.window_warm
                glow.rect(shade(col, rng.uniform(0.55, 1.0)), wx, wy, 0.8, 1.0)
    edge = rng.choice(neon)
    glow.rect(edge, x0, ground - h, 0.18, h)
    glow.rect(edge, x0, ground - h, w, 0.18)
    base.rect(palette.snow, x0 - 0.3, ground - h - 0.35, w + 0.6, 0.45)
    ax = x0 + w * 0.6
    base.line((60, 50, 80), (ax, ground - h), (ax, ground - h - 5.5), 0.22)
    glow.circle((255, 60, 60), ax, ground - h - 5.6, 0.45)
    return PropArt(base.finish(), glow.finish(bloom=0.8), ppm, ((x0 + w / 2) / total_w, ground / total_h), w, h)


def paint_ice_spire(rng: random.Random, palette: NightPalette) -> PropArt:
    h = rng.uniform(20.0, 34.0)
    w = rng.uniform(5.0, 7.0)
    ppm = 28.0
    total_w, total_h = w + 2.0, h + 1.0
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)
    cx = total_w / 2
    ground = total_h - 0.2
    ice = (150, 210, 240)
    shards = [(0.0, 1.0, 0.5), (-0.32, 0.62, 0.32), (0.34, 0.72, 0.3), (-0.12, 0.45, 0.25), (0.2, 0.38, 0.22)]
    for dx, hk, wk in sorted(shards, key=lambda s: s[1]):
        sx = cx + dx * w
        sh = h * hk
        half = w * wk / 2
        base.poly(shade(ice, 0.65), [(sx - half, ground), (sx, ground - sh), (sx + half, ground)])
        base.poly(ice, [(sx - half, ground), (sx, ground - sh), (sx + half * 0.15, ground)])
        base.poly((230, 248, 255), [(sx - half * 0.35, ground - sh * 0.35), (sx, ground - sh), (sx - half * 0.1, ground - sh * 0.4)])
        glow.line((60, 160, 200), (sx, ground - sh * 0.95), (sx, ground - sh * 0.15), 0.2)
    return PropArt(base.finish(), glow.finish(bloom=1.0), ppm, (0.5, ground / total_h), w, h)


def paint_mast(rng: random.Random, palette: NightPalette) -> PropArt:
    h = rng.uniform(40.0, 52.0)
    w = 3.2
    ppm = 22.0
    total_w, total_h = w + 2.0, h + 1.5
    base = Painter(total_w, total_h, ppm)
    glow = Painter(total_w, total_h, ppm, emissive=True)
    cx = total_w / 2
    ground = total_h - 0.2
    steel = (70, 76, 110)
    left = [(cx - w / 2, ground), (cx - 0.25, ground - h)]
    right = [(cx + w / 2, ground), (cx + 0.25, ground - h)]
    base.line(steel, *left, 0.25)
    base.line(steel, *right, 0.25)
    segments = 14
    for i in range(segments):
        t0, t1 = i / segments, (i + 1) / segments
        lx0 = cx - w / 2 + (w / 2 - 0.25) * t0
        lx1 = cx - w / 2 + (w / 2 - 0.25) * t1
        y0, y1 = ground - h * t0, ground - h * t1
        base.line(steel, (lx0, y0), (2 * cx - lx1, y1), 0.12)
        base.line(steel, (2 * cx - lx0, y0), (lx1, y1), 0.12)
        if i % 4 == 3:
            glow.circle((255, 50, 60), lx1 - 0.2, y1, 0.35)
            glow.circle((255, 50, 60), 2 * cx - lx1 + 0.2, y1, 0.35)
    glow.circle((255, 70, 70), cx, ground - h - 0.4, 0.55)
    return PropArt(base.finish(), glow.finish(bloom=1.0), ppm, (0.5, ground / total_h), w, h)


TOWER_PAINTERS = {
    "church": paint_church,
    "skyscraper": paint_skyscraper,
    "ice": paint_ice_spire,
    "mast": paint_mast,
}
