"""Cząsteczki w przestrzeni świata (iskry, śnieżny pył, dym), rzutowane jak każdy obiekt.

Wszystkie cząsteczki są świecące i rysowane jednym wywołaniem Surface.fblits
z BLEND_RGB_ADD, co w pygame-ce jest szybsze niż wiele osobnych blitów.
Surface.fblits: https://pyga.me/docs/ref/surface.html#pygame.Surface.fblits
"""
from __future__ import annotations

import math
import random

import pygame

from nocny_lot.core.camera import Camera
from nocny_lot.core.glow import GlowCache

Color = tuple[int, int, int]

MAX_PARTICLES = 900


class Particle:
    __slots__ = ("x", "y", "z", "vx", "vy", "vz", "life", "max_life", "size", "color", "gravity", "drag")

    def __init__(self, x, y, z, vx, vy, vz, life, size, color, gravity, drag) -> None:
        self.x, self.y, self.z = x, y, z
        self.vx, self.vy, self.vz = vx, vy, vz
        self.life = self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity
        self.drag = drag


class ParticleSystem:
    def __init__(self, glows: GlowCache, rng: random.Random | None = None) -> None:
        self.glows = glows
        self.rng = rng or random.Random()
        self.items: list[Particle] = []

    def clear(self) -> None:
        self.items.clear()

    def emit(self, x, y, z, vx, vy, vz, life, size, color, gravity=0.0, drag=1.5) -> None:
        if len(self.items) < MAX_PARTICLES:
            self.items.append(Particle(x, y, z, vx, vy, vz, life, size, color, gravity, drag))

    def burst(
        self,
        x: float,
        y: float,
        z: float,
        count: int,
        speed: float,
        colors: tuple[Color, ...],
        size: float = 0.35,
        life: float = 0.9,
        gravity: float = -6.0,
        inherit_vz: float = 0.0,
    ) -> None:
        rnd = self.rng.random
        for _ in range(count):
            theta = rnd() * math.tau
            phi = math.acos(2.0 * rnd() - 1.0)
            s = speed * (0.35 + rnd() * 0.65)
            self.emit(
                x, y, z,
                math.sin(phi) * math.cos(theta) * s,
                math.cos(phi) * s,
                math.sin(phi) * math.sin(theta) * s + inherit_vz,
                life * (0.6 + rnd() * 0.6),
                size * (0.6 + rnd() * 0.8),
                colors[int(rnd() * len(colors))],
                gravity,
            )

    def update(self, dt: float) -> None:
        alive: list[Particle] = []
        for p in self.items:
            p.life -= dt
            if p.life <= 0.0:
                continue
            k = math.exp(-p.drag * dt)
            p.vx *= k
            p.vy = p.vy * k + p.gravity * dt
            p.vz *= k
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.z += p.vz * dt
            alive.append(p)
        self.items = alive

    def draw(self, target: pygame.Surface, camera: Camera) -> None:
        batch: list[tuple[pygame.Surface, tuple[int, int]]] = []
        get = self.glows.get
        for p in self.items:
            proj = camera.project(p.x, p.y, p.z)
            if proj is None:
                continue
            sx, sy, ppm = proj
            fade = p.life / p.max_life
            radius = p.size * ppm * (0.5 + 0.5 * fade)
            if radius < 0.6:
                continue
            radius = min(radius, 28.0)  # cząstka tuż przy kamerze nie może zalać ekranu
            surf = get(p.color, radius, min(1.0, fade * 1.4))
            half = surf.get_width() // 2
            batch.append((surf, (int(sx) - half, int(sy) - half)))
        if batch:
            target.fblits(batch, pygame.BLEND_RGB_ADD)
