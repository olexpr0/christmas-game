"""Sanie gracza: sterowanie z bezwładnością, przyspieszenie reniferów, zdrowie i zapasy.

Całkowanie ruchu (prędkość, przyspieszenie, dt): https://gafferongames.com/post/integration_basics/
Wygładzanie wykładnicze: core/easing.py (damp)
"""
from __future__ import annotations

from nocny_lot.config import PLAYER_X_LIMIT, PLAYER_Y_MAX, PLAYER_Y_MIN
from nocny_lot.core.easing import clamp, damp
from nocny_lot.gameplay.upgrades import SleighStats

LATERAL_ACCEL = 74.0
VERTICAL_ACCEL = 52.0
LATERAL_DRAG = 3.4
VERTICAL_DRAG = 3.8
MAX_VX = 23.0
MAX_VY = 15.0
BOOST_FACTOR = 1.55
INVULN_TIME = 1.6
THROW_COOLDOWN = 0.28
SNOWBALL_COOLDOWN = 0.18


class Sleigh:
    def __init__(self, stats: SleighStats, base_speed: float) -> None:
        self.stats = stats
        self.x, self.y, self.z = 0.0, 22.0, 0.0
        self.vx = self.vy = 0.0
        self.speed = base_speed
        self.bank = 0.0          # stopnie, dodatnie = przechył w lewo (konwencja pygame.transform.rotate)
        self.hearts = stats.max_hearts
        self.invuln = 0.0
        self.stamina = stats.stamina_max
        self.boosting = False
        self.gifts = stats.capacity
        self.snow_charges = float(stats.snow_charges)
        self.throw_cd = 0.0
        self.snow_cd = 0.0
        self.snow_regen_mult = 1.0  # w walce z Krampusem śnieżki lepią się szybciej
        self.anim = 0.0

    @property
    def alive(self) -> bool:
        return self.hearts > 0

    @property
    def frame(self) -> int:
        return int(self.anim * 4) % 4

    def update(self, dt: float, ax: float, ay: float, boost: bool, base_speed: float, wind: float) -> None:
        # Przyspieszenie z oporem daje "pływające", ale precyzyjne prowadzenie sań.
        self.vx += (ax * LATERAL_ACCEL * self.stats.agility - self.vx * LATERAL_DRAG + wind) * dt
        self.vy += (ay * VERTICAL_ACCEL * self.stats.agility - self.vy * VERTICAL_DRAG) * dt
        self.vx = clamp(self.vx, -MAX_VX, MAX_VX)
        self.vy = clamp(self.vy, -MAX_VY, MAX_VY)
        self.x += self.vx * dt
        self.y += self.vy * dt
        if abs(self.x) > PLAYER_X_LIMIT:
            self.x = clamp(self.x, -PLAYER_X_LIMIT, PLAYER_X_LIMIT)
            self.vx *= -0.2
        if not PLAYER_Y_MIN <= self.y <= PLAYER_Y_MAX:
            self.y = clamp(self.y, PLAYER_Y_MIN, PLAYER_Y_MAX)
            self.vy = 0.0

        self.boosting = boost and self.stamina > 0.05
        if self.boosting:
            self.stamina = max(0.0, self.stamina - dt)
        else:
            self.stamina = min(self.stats.stamina_max, self.stamina + self.stats.stamina_regen * dt)
        target_speed = base_speed * (BOOST_FACTOR if self.boosting else 1.0)
        self.speed = damp(self.speed, target_speed, 2.4, dt)
        self.z += self.speed * dt

        self.bank = damp(self.bank, -self.vx * 1.05, 9.0, dt)
        self.anim += dt * (self.speed / 26.0) * 2.4
        self.invuln = max(0.0, self.invuln - dt)
        self.throw_cd = max(0.0, self.throw_cd - dt)
        self.snow_cd = max(0.0, self.snow_cd - dt)
        regen = self.stats.snow_regen * self.snow_regen_mult
        self.snow_charges = min(float(self.stats.snow_charges), self.snow_charges + regen * dt)

    def take_hit(self) -> bool:
        """Zwraca True, jeśli sanie faktycznie straciły serce (nie były nietykalne)."""
        if self.invuln > 0.0 or not self.alive:
            return False
        self.hearts -= 1
        self.invuln = INVULN_TIME
        self.vx *= -0.4
        return True

    def heal(self) -> bool:
        if self.hearts >= self.stats.max_hearts:
            return False
        self.hearts += 1
        return True

    def can_throw(self) -> bool:
        return self.gifts > 0 and self.throw_cd <= 0.0

    def can_snowball(self) -> bool:
        return self.snow_charges >= 1.0 and self.snow_cd <= 0.0
