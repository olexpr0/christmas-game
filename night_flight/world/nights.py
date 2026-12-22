"""Night (level) definitions. Data is kept apart from logic to make balancing easy."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NightDef:
    index: int                 # 0..5 for the campaign, -1 for endless mode
    name: str
    tagline: str
    palette: str
    length: float              # distance to dawn [m]
    speed: float               # base flight speed [m/s]
    target: int                # how many gifts have to be delivered
    want_ratio: float          # fraction of houses waiting for a gift
    house_density: float
    tree_density: float
    tower_kind: str
    tower_rate: float
    drone_rate: float = 0.0
    crow_rate: float = 0.0
    storm_rate: float = 0.0
    roads: bool = True
    snow: int = 160
    wind: bool = False
    boss: bool = False
    hazards: tuple[str, ...] = ()
    music: str = "flight"

    @property
    def endless(self) -> bool:
        return self.index < 0


NIGHTS: tuple[NightDef, ...] = (
    NightDef(
        0, "Sleeping village", "The first star is out. The village sleeps and the chimneys wait.",
        "village", length=1700, speed=26, target=6, want_ratio=0.26, house_density=0.6, tree_density=0.5,
        tower_kind="church", tower_rate=0.22, hazards=("church towers",),
    ),
    NightDef(
        1, "River town", "Denser streets, more towers and crows that never sleep.",
        "river_town", length=2100, speed=28, target=10, want_ratio=0.24, house_density=0.68, tree_density=0.35,
        tower_kind="church", tower_rate=0.42, crow_rate=0.32, hazards=("towers", "flocks of crows"),
    ),
    NightDef(
        2, "Blizzard peaks", "The wind pushes the sleigh and lightning strikes from the storm clouds.",
        "peaks", length=2300, speed=29, target=10, want_ratio=0.34, house_density=0.4, tree_density=0.9,
        tower_kind="ice", tower_rate=0.5, crow_rate=0.2, storm_rate=0.32, roads=False, snow=420, wind=True,
        hazards=("ice spires", "lightning", "crosswind"),
    ),
    NightDef(
        3, "Neon metropolis", "Skyscrapers all around, and Krampus drones on patrol.",
        "metropolis", length=2500, speed=32, target=13, want_ratio=0.22, house_density=0.72, tree_density=0.25,
        tower_kind="skyscraper", tower_rate=0.75, drone_rate=0.5, snow=120,
        hazards=("skyscrapers", "drones"), music="flight",
    ),
    NightDef(
        4, "Under the aurora", "The most beautiful night of the year and the busiest sky.",
        "aurora", length=2700, speed=33, target=15, want_ratio=0.25, house_density=0.62, tree_density=0.5,
        tower_kind="mast", tower_rate=0.5, drone_rate=0.38, crow_rate=0.3, storm_rate=0.22, snow=220,
        hazards=("masts", "drones", "crows", "lightning"),
    ),
    NightDef(
        5, "Krampus chase", "Krampus wants to turn the gifts into coal. Stop him with snowballs.",
        "krampus", length=3600, speed=31, target=10, want_ratio=0.22, house_density=0.6, tree_density=0.4,
        tower_kind="church", tower_rate=0.3, drone_rate=0.12, snow=200, boss=True,
        hazards=("Krampus", "coal", "drones"), music="boss",
    ),
)

ENDLESS = NightDef(
    -1, "Endless", "Fly for as long as the sleigh holds. It gets harder with every kilometer.",
    "aurora", length=float("inf"), speed=28, target=0, want_ratio=0.25, house_density=0.62, tree_density=0.45,
    tower_kind="mast", tower_rate=0.35, drone_rate=0.3, crow_rate=0.3, storm_rate=0.18, snow=220,
    hazards=("everything at once",),
)

ENDLESS_TOWER_CYCLE = ("church", "mast", "ice", "skyscraper")
