"""Elf workshop upgrades and the sleigh statistics that result from them."""
from __future__ import annotations

from dataclasses import dataclass

MAX_LEVEL = 4


@dataclass(frozen=True, slots=True)
class Upgrade:
    id: str
    name: str
    description: str
    costs: tuple[int, int, int, int]

    def cost(self, level: int) -> int | None:
        """Cost of the next level, or None if the upgrade is already maxed out."""
        return self.costs[level] if level < MAX_LEVEL else None


UPGRADES: tuple[Upgrade, ...] = (
    Upgrade("reindeer", "Tireless reindeer", "The boost lasts longer and recharges faster.", (20, 45, 80, 130)),
    Upgrade("runners", "Oak runners", "One more heart for every night.", (30, 60, 100, 160)),
    Upgrade("sack", "Roomy sack", "Five more gifts at the start.", (15, 35, 65, 105)),
    Upgrade("aim", "Star sight", "The crosshair locks chimneys from farther away.", (25, 50, 85, 135)),
    Upgrade("magnet", "Star magnet", "Stars fly to the sleigh from afar.", (18, 40, 70, 110)),
    Upgrade("snow", "Snow supply", "More snowballs, recharged faster.", (22, 48, 82, 125)),
)

UPGRADES_BY_ID = {u.id: u for u in UPGRADES}


@dataclass(frozen=True, slots=True)
class SleighStats:
    max_hearts: int = 3
    stamina_max: float = 2.4
    stamina_regen: float = 0.45
    capacity: int = 18
    assist_radius: float = 2.4
    magnet_radius: float = 2.6
    snow_charges: int = 3
    snow_regen: float = 0.55   # charges per second
    agility: float = 1.0


def stats_for(levels: dict[str, int]) -> SleighStats:
    def lv(key: str) -> int:
        return max(0, min(MAX_LEVEL, int(levels.get(key, 0))))

    return SleighStats(
        max_hearts=3 + lv("runners"),
        stamina_max=2.4 + 0.75 * lv("reindeer"),
        stamina_regen=0.45 + 0.12 * lv("reindeer"),
        capacity=18 + 5 * lv("sack"),
        assist_radius=2.4 + 0.7 * lv("aim"),
        magnet_radius=2.6 + 2.6 * lv("magnet"),
        snow_charges=3 + lv("snow") // 2 + (1 if lv("snow") >= 4 else 0),
        snow_regen=0.55 + 0.16 * lv("snow"),
        agility=1.0,
    )
