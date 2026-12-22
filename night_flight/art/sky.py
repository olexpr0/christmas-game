"""Sky and ground: gradient, stars, the first star, moon, aurora, mountains, streets with lamps.

The ground uses the same projection as the objects, so stripes and streets converge
at the vanishing point on the horizon (the classic pseudo-3D technique known from racing games).
"""
from __future__ import annotations

import math
import random

import numpy as np
import pygame

from night_flight.art.paint import mix, shade, vertical_gradient
from night_flight.art.palette import NightPalette
from night_flight.config import DRAW_DISTANCE, FOCAL, HORIZON_Y, ROADS_X, SCREEN_H, SCREEN_W
from night_flight.core.camera import Camera
from night_flight.core.glow import GlowCache, radial_glow
from night_flight.core.sprites import fog_amount

FIRST_STAR_POS = (int(SCREEN_W * 0.79), 74)


def _glare(size: int, color: tuple[int, int, int]) -> pygame.Surface:
    """Cross-shaped glare of the brightest star (two rays and a core)."""
    half = size // 2
    ys, xs = np.ogrid[-half : half + 1, -half : half + 1]
    ax, ay = np.abs(xs) / half, np.abs(ys) / half
    rays = np.clip(1 - ax, 0, 1) ** 3 * np.clip(1 - ay * 18, 0, 1) + np.clip(1 - ay, 0, 1) ** 3 * np.clip(1 - ax * 18, 0, 1)
    core = np.clip(1 - np.sqrt(ax**2 + ay**2) * 3.2, 0, 1) ** 2
    k = np.clip(rays * 0.9 + core, 0, 1)
    rgb = np.stack([(k * c).astype(np.uint8) for c in color], axis=-1)
    return pygame.surfarray.make_surface(rgb.transpose(1, 0, 2)).convert()


class SkyRenderer:
    def __init__(self, palette: NightPalette, glows: GlowCache, seed: int = 3) -> None:
        self.palette = palette
        self.glows = glows
        rng = random.Random(seed)
        self.gradient = vertical_gradient(SCREEN_W, HORIZON_Y + 60, [
            (0.0, palette.sky_top), (0.55, palette.sky_mid), (0.92, palette.sky_horizon), (1.0, palette.fog),
        ])
        self.stars = [
            (rng.uniform(0, SCREEN_W), rng.uniform(0, HORIZON_Y * 0.92), rng.uniform(0, math.tau), rng.uniform(0.6, 2.4), rng.choice((1, 1, 1, 2, 2, 3)))
            for _ in range(palette.star_density)
        ]
        self.first_star = _glare(84, (255, 226, 150))
        self._build_moon()
        self.aurora_layers = self._build_aurora(rng) if palette.aurora else []
        self.far_layer = self._build_mountains(rng, palette.mountains[0], 0.55, 92)
        self.near_layer = self._build_skyline(rng) if palette.skyline else self._build_mountains(rng, palette.mountains[1], 0.85, 58)
        self.milky_way = self._build_milky_way(rng)
        self.mist = self._build_mist()
        self.far_lights = None if palette.skyline else self._build_far_lights(rng)
        self._meteor_rng = random.Random(seed * 31 + 7)
        self._next_meteor = 3.0
        self._meteor: tuple[float, float, float, float, float] | None = None  # (start_t, x, y, dx, dy)

    # --- building the layers ----------------------------------------------------
    def _build_milky_way(self, rng: random.Random) -> pygame.Surface:
        """The Milky Way: a diagonal band of soft noise with denser stars (additive layer)."""
        width, height = SCREEN_W * 2, HORIZON_Y
        lw, lh = width // 8, height // 8
        nrng = np.random.default_rng(rng.randrange(1 << 30))
        ys, xs = np.mgrid[0:lh, 0:lw].astype(np.float64)
        # Distance from the band axis, which runs diagonally across the sky.
        axis_y = lh * 0.15 + (xs / lw) * lh * 0.7
        band = np.exp(-(((ys - axis_y) / (lh * 0.22)) ** 2))
        noise = nrng.random((lh, lw))
        noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 4
        k = np.clip(band * (0.35 + 0.65 * noise), 0, 1) * 0.2
        color = mix(self.palette.sky_mid, (190, 200, 255), 0.6)
        rgb = np.stack([(k * c).astype(np.uint8) for c in color], axis=-1)
        small = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2))
        surf = pygame.transform.smoothscale(small, (width, height)).convert()
        for _ in range(int(self.palette.star_density * 2.5)):  # dense star dust inside the band
            x = rng.uniform(0, width)
            y = height * 0.15 + (x / width) * height * 0.7 + rng.gauss(0, height * 0.08)
            if 0 <= y < height:
                c = rng.randint(70, 150)
                surf.set_at((int(x), int(y)), (c, c, min(255, c + 30)))
        return surf

    def _build_mist(self) -> pygame.Surface:
        """Mist at the horizon: softly blends the mountains into the ground and adds depth."""
        height = 90
        ys = np.linspace(-1.0, 1.0, height)
        k = np.exp(-(ys * 2.2) ** 2) * 0.32
        color = mix(self.palette.fog, (255, 255, 255), 0.25)
        column = np.stack([(k * c).astype(np.uint8) for c in color], axis=-1)[None, :, :]
        strip = pygame.surfarray.make_surface(column)
        return pygame.transform.scale(strip, (SCREEN_W, height)).convert()

    def _build_far_lights(self, rng: random.Random) -> pygame.Surface:
        """Distant villages at the foot of the mountains: clusters of tiny warm lights."""
        width, height = SCREEN_W * 2, 16
        surf = pygame.Surface((width, height))
        warm = self.palette.lamp
        for _ in range(26):
            cx = rng.uniform(0, width)
            for _ in range(rng.randint(3, 12)):
                x, y = int(cx + rng.gauss(0, 14)) % width, int(min(height - 1, abs(rng.gauss(0, 4))))
                surf.set_at((x, height - 1 - y), shade(warm, rng.uniform(0.35, 0.8)))
        return surf.convert()

    def _draw_meteor(self, target: pygame.Surface, t: float, oy: float) -> None:
        """A shooting star every few seconds: a short streak across the upper part of the sky."""
        rng = self._meteor_rng
        if self._meteor is None and t >= self._next_meteor:
            self._meteor = (t, rng.uniform(200, SCREEN_W - 100), rng.uniform(20, 110), rng.choice((-1, 1)) * rng.uniform(380, 520), rng.uniform(140, 220))
        if self._meteor is None:
            return
        start, x0, y0, dx, dy = self._meteor
        k = (t - start) / 0.75
        if k >= 1.0 or k < 0:
            self._meteor = None
            self._next_meteor = t + rng.uniform(4.0, 9.0)
            return
        for i in range(8):
            kk = max(0.0, k - i * 0.025)
            fade = (1 - i / 8) * math.sin(k * math.pi)
            self.glows.draw(target, (220, 230, 255), x0 + dx * kk, y0 + dy * kk + oy, 4 - i * 0.35, fade)

    def _build_moon(self) -> None:
        p = self.palette
        r = 40 if p.key == "krampus" else 32
        self.moon_pos = (int(SCREEN_W * 0.33), 104)  # away from the HUD in the top left corner
        moon = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(moon, p.moon, (r + 1, r + 1), r)
        rng = random.Random(11)
        for _ in range(5):
            cx, cy = rng.uniform(r * 0.6, r * 1.4), rng.uniform(r * 0.6, r * 1.4)
            pygame.draw.circle(moon, (*shade(p.moon, 0.94), 255), (cx, cy), rng.uniform(2, 5))
        self.moon = moon.convert_alpha()
        self.moon_glow = radial_glow(r * 4, shade(p.moon, 0.32), falloff=2.4)

    def _build_aurora(self, rng: random.Random) -> list[tuple[pygame.Surface, float, float]]:
        layers = []
        width, height = SCREEN_W * 2, 190
        xs = np.arange(width)
        for i, color in enumerate(self.palette.aurora):
            phase = rng.uniform(0, math.tau)
            top = 40 + i * 18 + 26 * np.sin(xs / width * math.tau * 3 + phase) + 14 * np.sin(xs / width * math.tau * 7 + phase * 2)
            ys = np.arange(height)[:, None]
            rel = (ys - top[None, :]) / 110.0
            curtain = np.where(rel >= 0, np.exp(-rel * 3.2), np.exp(rel * 14.0))
            shimmer = 0.55 + 0.45 * np.sin(xs / 9.0 + phase)[None, :] ** 2
            k = np.clip(curtain * shimmer * 0.75, 0, 1)
            rgb = np.stack([(k * c).astype(np.uint8) for c in color], axis=-1)
            surf = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2)).convert()
            layers.append((surf, 6.0 + i * 5.0, 30.0 + i * 12))
        return layers

    def _build_mountains(self, rng: random.Random, color, snow_k: float, peak_h: int) -> pygame.Surface:
        width, height = SCREEN_W * 2, peak_h + 40
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        pts = [(0, height)]
        x = 0
        peaks = []
        while x < width:
            px = x + rng.uniform(60, 160)
            py = height - rng.uniform(peak_h * 0.35, peak_h)
            peaks.append((px, py))
            pts.append((px, py))
            x = px
        pts.append((width, height))
        pygame.draw.polygon(surf, color, pts)
        snow = mix(self.palette.snow_shade, color, 1 - snow_k)
        for (px, py) in peaks:
            cap = (height - py) * 0.28
            pygame.draw.polygon(surf, snow, [
                (px - cap * 0.9, py + cap), (px, py), (px + cap * 0.9, py + cap), (px + cap * 0.3, py + cap * 0.7), (px - cap * 0.2, py + cap * 1.05),
            ])
        return surf.convert_alpha()

    def _build_skyline(self, rng: random.Random) -> pygame.Surface:
        width, height = SCREEN_W * 2, 130
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        x = 0
        base = mix(self.palette.mountains[1], (10, 6, 30), 0.3)
        neon = self.palette.neon
        while x < width:
            bw = rng.randint(24, 70)
            bh = rng.randint(30, height - 6)
            pygame.draw.rect(surf, base, (x, height - bh, bw, bh))
            for wy in range(height - bh + 6, height - 4, 7):
                for wx in range(x + 4, x + bw - 4, 6):
                    if rng.random() < 0.28:
                        col = rng.choice(neon) if rng.random() < 0.5 else self.palette.window_warm
                        surf.fill(shade(col, 0.75), (wx, wy, 2, 3))
            x += bw + rng.randint(0, 6)
        return surf.convert_alpha()

    # --- drawing --------------------------------------------------------------
    def draw(self, target: pygame.Surface, camera: Camera, t: float) -> None:
        oy = camera.offset_y
        target.blit(self.gradient, (0, oy))
        cam_shift = camera.x * 3.0
        mw_x = -((cam_shift * 0.2) % self.milky_way.get_width())
        target.blit(self.milky_way, (mw_x, oy), special_flags=pygame.BLEND_RGB_ADD)
        if mw_x + self.milky_way.get_width() < SCREEN_W:
            target.blit(self.milky_way, (mw_x + self.milky_way.get_width(), oy), special_flags=pygame.BLEND_RGB_ADD)
        self._draw_meteor(target, t, oy)
        # Stars (they twinkle by picking a brightness level)
        batch = []
        for x, y, phase, speed, size in self.stars:
            twinkle = 0.55 + 0.45 * math.sin(t * speed + phase)
            sx = (x - cam_shift * 0.2) % SCREEN_W
            surf = self.glows.get((210, 220, 255), size + 0.6, twinkle)
            batch.append((surf, (int(sx) - surf.get_width() // 2, int(y + oy) - surf.get_height() // 2)))
        target.fblits(batch, pygame.BLEND_RGB_ADD)
        # The moon and its glow
        mx, my = self.moon_pos[0] - cam_shift * 0.4, self.moon_pos[1] + oy
        target.blit(self.moon_glow, (mx - self.moon_glow.get_width() // 2, my - self.moon_glow.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        target.blit(self.moon, (mx - self.moon.get_width() // 2, my - self.moon.get_height() // 2))
        # The first star: the brightest one, pulsing gently
        self.draw_first_star(target, FIRST_STAR_POS[0] - cam_shift * 0.4, FIRST_STAR_POS[1] + oy, t)
        # Aurora
        for surf, speed, y in self.aurora_layers:
            off = -((t * speed + cam_shift * 0.6) % SCREEN_W)
            target.blit(surf, (off, y + oy), special_flags=pygame.BLEND_RGB_ADD)
            target.blit(surf, (off + surf.get_width(), y + oy), special_flags=pygame.BLEND_RGB_ADD)
        # Mountains or city skyline with parallax
        self._draw_layer(target, self.far_layer, cam_shift * 0.5, oy)
        self._draw_layer(target, self.near_layer, cam_shift * 1.0, oy)
        if self.far_lights is not None:
            self._draw_layer(target, self.far_lights, cam_shift * 1.0, oy, pygame.BLEND_RGB_ADD)
        target.blit(self.mist, (0, HORIZON_Y - self.mist.get_height() // 2 + oy), special_flags=pygame.BLEND_RGB_ADD)

    def draw_first_star(self, target: pygame.Surface, x: float, y: float, t: float, scale: float = 1.0) -> None:
        pulse = 0.85 + 0.15 * math.sin(t * 1.7)
        self.glows.draw(target, (255, 196, 90), x, y, 46 * scale * pulse, 0.5)
        glare = self.first_star if scale == 1.0 else pygame.transform.smoothscale_by(self.first_star, scale)
        target.blit(glare, (x - glare.get_width() // 2, y - glare.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

    @staticmethod
    def _draw_layer(target: pygame.Surface, layer: pygame.Surface, shift: float, oy: float, flags: int = 0) -> None:
        w = layer.get_width()
        x = -(shift % w)
        y = HORIZON_Y - layer.get_height() + 4 + oy
        target.blit(layer, (x, y), special_flags=flags)
        if x + w < SCREEN_W:
            target.blit(layer, (x + w, y), special_flags=flags)


class GroundRenderer:
    STRIPE_LEN = 16.0
    SEGMENTS = 9
    LAMP_SPACING = 18.0

    def __init__(self, palette: NightPalette, glows: GlowCache, roads: bool = True) -> None:
        self.palette = palette
        self.glows = glows
        self.roads = roads
        self.gradient = vertical_gradient(SCREEN_W, SCREEN_H - HORIZON_Y + 40, [
            (0.0, palette.fog), (0.12, palette.ground_far), (1.0, palette.ground_near),
        ])

    def draw(self, target: pygame.Surface, camera: Camera) -> None:
        oy = camera.offset_y
        target.blit(self.gradient, (0, HORIZON_Y + oy))
        dz_bottom = camera.y * FOCAL / max(1.0, SCREEN_H - HORIZON_Y)
        z_near = camera.z + dz_bottom
        z_far = camera.z + DRAW_DISTANCE

        # Cross stripes: a subtle cue of speed.
        k = math.floor(z_near / self.STRIPE_LEN)
        while k * self.STRIPE_LEN < z_far:
            if k % 2:
                y_near = min(SCREEN_H, camera.ground_screen_y(k * self.STRIPE_LEN))
                y_far = camera.ground_screen_y((k + 1) * self.STRIPE_LEN)
                if y_near > y_far:
                    target.fill((7, 7, 6), (0, int(y_far), SCREEN_W, int(y_near - y_far) + 1), special_flags=pygame.BLEND_RGB_SUB)
            k += 1

        if self.roads:
            self._draw_roads(target, camera, z_near, z_far)

    def _draw_roads(self, target: pygame.Surface, camera: Camera, z_near: float, z_far: float) -> None:
        p = self.palette
        bounds = [z_near + (z_far - z_near) * (i / self.SEGMENTS) ** 2 for i in range(self.SEGMENTS + 1)]
        for rx in ROADS_X:
            for i in range(self.SEGMENTS):
                za, zb = bounds[i], bounds[i + 1]
                corners = [camera.project(rx + dx, 0.0, z) for dx, z in ((-2.6, za), (2.6, za), (2.6, zb), (-2.6, zb))]
                if any(c is None for c in corners):
                    continue
                fog = fog_amount((za + zb) / 2 - camera.z)
                pygame.draw.polygon(target, mix(p.road, p.fog, fog), [(c[0], c[1]) for c in corners])  # type: ignore[index]
        # Lamps along the streets (rows of lights converging on the horizon)
        z = math.ceil(z_near / self.LAMP_SPACING) * self.LAMP_SPACING
        batch = []
        lamp = p.lamp
        while z < z_far:
            fog = fog_amount(z - camera.z)
            for rx in ROADS_X:
                for side in (-3.4, 3.4):
                    proj = camera.project(rx + side, 4.4, z)
                    if proj is None:
                        continue
                    sx, sy, ppm = proj
                    if not -40 < sx < SCREEN_W + 40:
                        continue
                    if ppm > 3.0:
                        base_y = sy + 4.4 * ppm
                        pygame.draw.line(target, mix((40, 40, 70), p.fog, fog), (sx, sy), (sx, base_y), max(1, int(ppm * 0.16)))
                    surf = self.glows.get(lamp, max(2.0, ppm * 1.1), 1.0 - fog * 0.8)
                    half = surf.get_width() // 2
                    batch.append((surf, (int(sx) - half, int(sy) - half)))
            z += self.LAMP_SPACING
        if batch:
            target.fblits(batch, pygame.BLEND_RGB_ADD)
