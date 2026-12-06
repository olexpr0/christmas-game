"""Opady śniegu w przestrzeni kamery: płatki nadlatują z głębi i dają poczucie prędkości.

Model rzutu otworkowego: https://en.wikipedia.org/wiki/Pinhole_camera_model
Flagi mieszania (BLEND_RGB_ADD): https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import random

import pygame

from nocny_lot.config import CENTER_X, FOCAL, HORIZON_Y, SCREEN_H, SCREEN_W
from nocny_lot.core.camera import Camera
from nocny_lot.core.glow import GlowCache

BOX_X = 42.0
BOX_Y = 26.0
NEAR_Z, FAR_Z = 1.2, 70.0


class Snowfall:
    def __init__(self, count: int, glows: GlowCache, seed: int = 5) -> None:
        self.glows = glows
        rng = random.Random(seed)
        # Płatki trzymamy we współrzędnych względem kamery, bo zawsze otaczają gracza.
        self.flakes = [
            [rng.uniform(-BOX_X, BOX_X), rng.uniform(-BOX_Y, BOX_Y), rng.uniform(NEAR_Z, FAR_Z), rng.uniform(0.04, 0.09), rng.uniform(1.0, 2.6)]
            for _ in range(count)
        ]
        self.rng = rng

    def update(self, dt: float, forward_speed: float, cam_vx: float, cam_vy: float, wind: float) -> None:
        """cam_vx/cam_vy: prędkość kamery [m/s], bo płatki żyją w jej układzie współrzędnych."""
        rnd = self.rng.uniform
        for f in self.flakes:
            f[0] += (wind * 0.6 - cam_vx) * dt
            f[1] -= (f[4] + cam_vy) * dt
            f[2] -= forward_speed * dt
            if f[2] < NEAR_Z:
                f[0], f[1], f[2] = rnd(-BOX_X, BOX_X), rnd(-BOX_Y, BOX_Y), FAR_Z
            if f[1] < -BOX_Y:
                f[1] += BOX_Y * 2
            elif f[1] > BOX_Y:
                f[1] -= BOX_Y * 2
            if f[0] < -BOX_X:
                f[0] += BOX_X * 2
            elif f[0] > BOX_X:
                f[0] -= BOX_X * 2

    def draw(self, target: pygame.Surface, camera: Camera) -> None:
        batch = []
        get = self.glows.get
        ox, oy = camera.offset_x, camera.offset_y
        for x, y, z, size, _ in self.flakes:
            s = FOCAL / z
            sx = CENTER_X + x * s + ox
            sy = HORIZON_Y - y * s + oy
            if not (0 <= sx < SCREEN_W and 0 <= sy < SCREEN_H):
                continue
            r = size * s
            if r < 0.7:
                r = 0.7
            surf = get((200, 210, 240), min(r * 1.6, 6.0), 0.55 if z > 20 else 0.8)
            half = surf.get_width() // 2
            batch.append((surf, (int(sx) - half, int(sy) - half)))
        if batch:
            target.fblits(batch, pygame.BLEND_RGB_ADD)
