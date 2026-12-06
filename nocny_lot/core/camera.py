"""Kamera pseudo-3D: rzut perspektywiczny punktów świata na ekran 2D.

Model rzutu otworkowego (pinhole): https://en.wikipedia.org/wiki/Pinhole_camera_model
Wstrząs kamery oparty na "traumie": https://www.youtube.com/watch?v=tu-Qe66AvtY (GDC, Squirrel Eiserloh)
"""
from __future__ import annotations

import math

from nocny_lot.config import (
    CAM_BACK,
    CAM_UP,
    CENTER_X,
    FOCAL,
    FP_BACK,
    FP_UP,
    HORIZON_Y,
    NEAR_PLANE,
)
from nocny_lot.core.easing import damp

Projection = tuple[float, float, float]  # (ekran_x, ekran_y, piksele_na_metr)


class Camera:
    def __init__(self) -> None:
        self.x = 0.0
        self.y = 20.0
        self.z = -CAM_BACK
        self.trauma = 0.0
        self.shake_enabled = True
        self._shake_t = 0.0
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.first_person = False  # True: kamera siedzi w saniach zamiast lecieć za nimi

    def _target(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        if self.first_person:
            return x, y + FP_UP, z - FP_BACK
        return x * 0.82, y + CAM_UP, z - CAM_BACK

    def snap_to(self, target_x: float, target_y: float, target_z: float) -> None:
        self.x, self.y, self.z = self._target(target_x, target_y, target_z)

    def follow(self, target_x: float, target_y: float, target_z: float, dt: float) -> None:
        # Kamera z tyłu podąża za saniami z lekkim opóźnieniem w poziomie, dzięki czemu
        # sanie przesuwają się po ekranie i widać przechył. Z pierwszej osoby jest szybsza.
        x, y, self.z = self._target(target_x, target_y, target_z)
        k = 3.0 if self.first_person else 1.0
        self.x = damp(self.x, x, 6.0 * k, dt)
        self.y = damp(self.y, y, 7.0 * k, dt)
        self._update_shake(dt)

    def add_trauma(self, amount: float) -> None:
        self.trauma = min(1.0, self.trauma + amount)

    def _update_shake(self, dt: float) -> None:
        self.trauma = max(0.0, self.trauma - dt * 1.6)
        self._shake_t += dt
        if not self.shake_enabled or self.trauma <= 0.0:
            self.offset_x = self.offset_y = 0.0
            return
        power = self.trauma * self.trauma * 18.0
        t = self._shake_t * 37.0
        self.offset_x = power * (math.sin(t * 1.3) + math.sin(t * 2.9) * 0.5) / 1.5
        self.offset_y = power * (math.sin(t * 1.7 + 1.0) + math.sin(t * 3.3) * 0.5) / 1.5

    def project(self, x: float, y: float, z: float) -> Projection | None:
        dz = z - self.z
        if dz < NEAR_PLANE:
            return None
        s = FOCAL / dz
        return (
            CENTER_X + (x - self.x) * s + self.offset_x,
            HORIZON_Y - (y - self.y) * s + self.offset_y,
            s,
        )

    def ground_screen_y(self, z: float, plane_y: float = 0.0) -> float:
        dz = max(NEAR_PLANE, z - self.z)
        return HORIZON_Y + (self.y - plane_y) * FOCAL / dz + self.offset_y

    def ray_to_plane(self, sx: float, sy: float, plane_y: float) -> tuple[float, float] | None:
        """Zwraca punkt (x, z) przecięcia promienia przez piksel z płaszczyzną y = plane_y."""
        dir_y = -(sy - HORIZON_Y - self.offset_y) / FOCAL
        if dir_y >= -1e-4:
            return None  # promień nad horyzontem nie trafi w płaszczyznę poniżej kamery
        t = (plane_y - self.y) / dir_y
        dir_x = (sx - CENTER_X - self.offset_x) / FOCAL
        return self.x + dir_x * t, self.z + t

    def ray_point(self, sx: float, sy: float, depth: float) -> tuple[float, float, float]:
        """Punkt świata leżący na promieniu przez piksel, w zadanej odległości od kamery."""
        dir_x = (sx - CENTER_X - self.offset_x) / FOCAL
        dir_y = -(sy - HORIZON_Y - self.offset_y) / FOCAL
        return self.x + dir_x * depth, self.y + dir_y * depth, self.z + depth
