"""Stan jednej nocy: wynik, combo, statystyki i ocena w gwiazdkach.

dataclasses: https://docs.python.org/3/library/dataclasses.html
"""
from __future__ import annotations

from dataclasses import dataclass

COMBO_TIERS = (0, 3, 6, 10, 15)  # od ilu trafień z rzędu rośnie mnożnik (x1..x5)
DELIVERY_POINTS = 100
PERFECT_BONUS = 60
STAR_POINTS = 25
DRONE_POINTS = 80
CROW_POINTS = 40
BOSS_HIT_POINTS = 50
BOSS_DOWN_POINTS = 2500


@dataclass
class Session:
    target: int
    score: int = 0
    deliveries: int = 0
    perfects: int = 0
    misses: int = 0
    combo: int = 0
    best_combo: int = 0
    stars: int = 0
    hits: int = 0
    knockdowns: int = 0
    distance: float = 0.0
    time: float = 0.0

    @property
    def multiplier(self) -> int:
        tier = 1
        for i, threshold in enumerate(COMBO_TIERS):
            if self.combo >= threshold:
                tier = i + 1
        return tier

    def deliver(self, perfect: bool) -> int:
        self.deliveries += 1
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        points = (DELIVERY_POINTS + (PERFECT_BONUS if perfect else 0)) * self.multiplier
        if perfect:
            self.perfects += 1
        self.score += points
        return points

    def miss(self) -> None:
        self.misses += 1
        self.combo = 0

    def crash(self) -> None:
        self.hits += 1
        self.combo = 0

    def collect_star(self) -> int:
        self.stars += 1
        self.score += STAR_POINTS
        return STAR_POINTS

    def knockdown(self, points: int) -> int:
        self.knockdowns += 1
        self.score += points * self.multiplier
        return points * self.multiplier

    def add_points(self, points: int) -> int:
        self.score += points
        return points

    def rating(self, won: bool, boss: bool) -> int:
        if not won:
            return 0
        if boss:
            return 1 + (self.hits <= 2) + (self.hits == 0 and self.deliveries >= self.target)
        ratio = self.deliveries / max(1, self.target)
        return 1 + (ratio >= 1.3) + (ratio >= 1.6 and self.hits <= 1)

    def reward(self, won: bool, boss: bool) -> int:
        """Gwiazdki do wydania w warsztacie: zebrane plus premia za ocenę."""
        return self.stars + self.rating(won, boss) * 10
