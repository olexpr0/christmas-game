"""Definicje nocy (poziomów). Dane oddzielone od logiki, żeby łatwo balansować grę.

dataclasses: https://docs.python.org/3/library/dataclasses.html
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NightDef:
    index: int                 # 0..5 dla kampanii, -1 dla trybu bez końca
    name: str
    tagline: str
    palette: str
    length: float              # dystans do świtu [m]
    speed: float               # bazowa prędkość lotu [m/s]
    target: int                # ile prezentów trzeba doręczyć
    want_ratio: float          # odsetek domów czekających na prezent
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
        0, "Uśpiona wioska", "Pierwsza gwiazdka już świeci. Wioska śpi, a kominy czekają.",
        "village", length=1700, speed=26, target=6, want_ratio=0.26, house_density=0.6, tree_density=0.5,
        tower_kind="church", tower_rate=0.22, hazards=("wieże kościołów",),
    ),
    NightDef(
        1, "Miasteczko nad rzeką", "Gęstsza zabudowa, wyższe wieże i wrony, które nie śpią.",
        "river_town", length=2100, speed=28, target=10, want_ratio=0.24, house_density=0.68, tree_density=0.35,
        tower_kind="church", tower_rate=0.42, crow_rate=0.32, hazards=("wieże", "stada wron"),
    ),
    NightDef(
        2, "Szczyty w zamieci", "Wiatr spycha sanie, a z burzowych chmur biją pioruny.",
        "peaks", length=2300, speed=29, target=10, want_ratio=0.34, house_density=0.4, tree_density=0.9,
        tower_kind="ice", tower_rate=0.5, crow_rate=0.2, storm_rate=0.32, roads=False, snow=420, wind=True,
        hazards=("lodowe iglice", "pioruny", "boczny wiatr"),
    ),
    NightDef(
        3, "Neonowa metropolia", "Drapacze chmur i drony Krampusa patrolują niebo.",
        "metropolis", length=2500, speed=32, target=13, want_ratio=0.22, house_density=0.72, tree_density=0.25,
        tower_kind="skyscraper", tower_rate=0.75, drone_rate=0.5, snow=120,
        hazards=("drapacze chmur", "drony"), music="flight",
    ),
    NightDef(
        4, "Pod zorzą", "Najpiękniejsza noc w roku i najtłoczniejsze niebo.",
        "aurora", length=2700, speed=33, target=15, want_ratio=0.25, house_density=0.62, tree_density=0.5,
        tower_kind="mast", tower_rate=0.5, drone_rate=0.38, crow_rate=0.3, storm_rate=0.22, snow=220,
        hazards=("maszty", "drony", "wrony", "pioruny"),
    ),
    NightDef(
        5, "Pościg Krampusa", "Krampus chce zamienić prezenty w węgiel. Zatrzymaj go śnieżkami.",
        "krampus", length=3600, speed=31, target=10, want_ratio=0.22, house_density=0.6, tree_density=0.4,
        tower_kind="church", tower_rate=0.3, drone_rate=0.12, snow=200, boss=True,
        hazards=("Krampus", "węgiel", "drony"), music="boss",
    ),
)

ENDLESS = NightDef(
    -1, "Bez końca", "Leć, dopóki sanie wytrzymają. Z każdym kilometrem robi się trudniej.",
    "aurora", length=float("inf"), speed=28, target=0, want_ratio=0.25, house_density=0.62, tree_density=0.45,
    tower_kind="mast", tower_rate=0.35, drone_rate=0.3, crow_rate=0.3, storm_rate=0.18, snow=220,
    hazards=("wszystko naraz",),
)

ENDLESS_TOWER_CYCLE = ("church", "mast", "ice", "skyscraper")
