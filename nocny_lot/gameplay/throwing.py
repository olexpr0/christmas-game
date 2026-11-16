"""Balistyka rzutu prezentem: przewidywanie miejsca lądowania i celowanie w punkt.

Rzut ukośny (równania ruchu): https://pl.wikipedia.org/wiki/Rzut_uko%C5%9Bny
Prezent dziedziczy prędkość sań, więc spada "przed nimi" po paraboli.
"""
from __future__ import annotations

import math

from nocny_lot.config import GRAVITY, THROW_FORWARD, THROW_UP
from nocny_lot.core.easing import clamp

Vec3 = tuple[float, float, float]

MIN_FORWARD = 8.0
MAX_FORWARD = 46.0
MAX_LATERAL = 20.0


def fall_time(y0: float, y_target: float, vy: float, g: float = GRAVITY) -> float:
    """Czas, po którym ciało rzucone z wysokości y0 z prędkością vy osiągnie y_target (opadając)."""
    disc = vy * vy + 2.0 * g * (y0 - y_target)
    if disc <= 0.0:
        return 0.0
    return (vy + math.sqrt(disc)) / g


def keyboard_velocity(sleigh_vx: float, sleigh_speed: float) -> Vec3:
    return sleigh_vx * 0.85, THROW_UP, sleigh_speed + THROW_FORWARD


def predict(origin: Vec3, velocity: Vec3, plane_y: float) -> tuple[float, float, float]:
    """Punkt (x, z) i czas przecięcia toru z płaszczyzną y = plane_y."""
    x0, y0, z0 = origin
    vx, vy, vz = velocity
    t = fall_time(y0, plane_y, vy)
    return x0 + vx * t, z0 + vz * t, t


def velocity_to(origin: Vec3, target_x: float, target_z: float, plane_y: float, sleigh_speed: float) -> Vec3:
    """Prędkość potrzebna, by trafić w (target_x, target_z) na wysokości plane_y (ograniczona zasięgiem rzutu)."""
    x0, y0, z0 = origin
    t = max(0.15, fall_time(y0, plane_y, THROW_UP))
    vz = clamp((target_z - z0) / t, sleigh_speed + MIN_FORWARD, sleigh_speed + MAX_FORWARD)
    vx = clamp((target_x - x0) / t, -MAX_LATERAL, MAX_LATERAL)
    return vx, THROW_UP, vz


def trajectory(origin: Vec3, velocity: Vec3, t_end: float, steps: int) -> list[Vec3]:
    x0, y0, z0 = origin
    vx, vy, vz = velocity
    pts = []
    for i in range(1, steps + 1):
        t = t_end * i / steps
        pts.append((x0 + vx * t, y0 + vy * t - 0.5 * GRAVITY * t * t, z0 + vz * t))
    return pts
