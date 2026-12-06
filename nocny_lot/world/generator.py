"""Proceduralny generator trasy: buduje świat odcinkami (chunkami) przed saniami.

Trudność rośnie z postępem nocy. Generator pilnuje, żeby zawsze istniał przelot
(najwyżej dwie wieże na odcinek, z odstępem) i żeby zagrożenia nie pojawiały się na starcie.
Generowanie proceduralne: https://en.wikipedia.org/wiki/Procedural_generation
random.Random (powtarzalne ziarno): https://docs.python.org/3/library/random.html#random.Random
"""
from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

from nocny_lot.art.library import PaletteArt
from nocny_lot.config import CHUNK_LEN, HOUSE_LANES, PLAYER_Y_MAX, PLAYER_Y_MIN
from nocny_lot.world.entities import CrowFlock, Drone, House, Pickup, Star, StormCell, Tower, Tree
from nocny_lot.world.nights import ENDLESS_TOWER_CYCLE, NightDef

if TYPE_CHECKING:
    from nocny_lot.world.world import World

SAFE_START = 140.0     # pierwsze metry bez zagrożeń, żeby gracz złapał sterowanie
ENDLESS_RAMP = 9000.0  # po tylu metrach tryb bez końca osiąga pełną trudność
TOWER_Z_WINDOW = 24.0  # wieże bliżej siebie (w głąb) tworzą jedną "bramkę"
MIN_TOWER_GAP = 9.0    # minimalny prześwit między krawędziami wież w bramce [m]


class WorldGenerator:
    def __init__(self, night: NightDef, art: PaletteArt, rng: random.Random) -> None:
        self.night = night
        self.art = art
        self.rng = rng
        self.next_z = 20.0
        self.last_storm_z = -1e9
        self.last_sack_z = 0.0
        self.recent_towers: list[tuple[float, float, float]] = []  # (x, z, połowa szerokości)

    def difficulty(self, z: float) -> float:
        if self.night.endless:
            return min(1.0, z / ENDLESS_RAMP)
        return min(1.0, z / self.night.length)

    def fill(self, world: World, up_to_z: float) -> None:
        while self.next_z < up_to_z:
            self._chunk(world, self.next_z)
            self.next_z += CHUNK_LEN

    # --- odcinek ----------------------------------------------------------------
    def _chunk(self, world: World, z0: float) -> None:
        if not self.night.endless and z0 > self.night.length + 120:
            return  # po świcie już nic nie budujemy
        rng, night = self.rng, self.night
        d = self.difficulty(z0)
        self._houses(world, z0)
        self._trees(world, z0)
        if z0 < SAFE_START:
            self._stars(world, z0, d)
            return
        hazard_k = (0.55 + 0.75 * d) if night.endless else (0.6 + 0.6 * d)
        self._towers(world, z0, hazard_k)
        if rng.random() < night.drone_rate * hazard_k:
            self._drones(world, z0, d)
        if rng.random() < night.crow_rate * hazard_k:
            self._crows(world, z0)
        if night.storm_rate and z0 - self.last_storm_z > 260 and rng.random() < night.storm_rate * hazard_k:
            self.last_storm_z = z0
            world.add(StormCell(rng.uniform(-16, 16), z0 + 20, 34.0, rng.uniform(120, 200), random.Random(rng.random())))
        self._stars(world, z0, d)
        self._pickups(world, z0)

    def _houses(self, world: World, z0: float) -> None:
        rng, night = self.rng, self.night
        for row in (6.0, 26.0):
            for lane in HOUSE_LANES:
                if rng.random() > night.house_density:
                    continue
                variant = rng.randrange(len(self.art.houses))
                x = lane + rng.uniform(-0.8, 0.8)
                side = 1 if x < 0 else -1  # kamera widzi bok zwrócony do środka trasy
                info = self.art.houses[variant][side]
                world.add(House(x, z0 + row + rng.uniform(-3, 3), variant, side, info, rng.random() < night.want_ratio, rng.uniform(0, math.tau)))

    def _trees(self, world: World, z0: float) -> None:
        rng = self.rng
        count = int(self.night.tree_density * 6 + rng.random() * 2)
        for _ in range(count):
            variant = rng.randrange(len(self.art.trees))
            x = rng.choice((-1, 1)) * rng.uniform(3.0, 40.0)
            world.add(Tree(x, z0 + rng.uniform(0, CHUNK_LEN), variant, self.art.trees[variant][1]))

    def _towers(self, world: World, z0: float, k: float) -> None:
        rng, night = self.rng, self.night
        kind = night.tower_kind
        if night.endless:
            kind = ENDLESS_TOWER_CYCLE[int(z0 // 1200) % len(ENDLESS_TOWER_CYCLE)]
        infos = self.art.towers[kind]
        # Wieże bliżej siebie niż TOWER_Z_WINDOW (także z poprzedniego odcinka) muszą
        # zostawić między krawędziami przelot co najmniej MIN_TOWER_GAP.
        self.recent_towers = [t for t in self.recent_towers if t[1] > z0 - TOWER_Z_WINDOW]
        for _ in range(2):
            if rng.random() > night.tower_rate * k:
                continue
            for _attempt in range(8):
                variant = rng.randrange(len(infos))
                half = infos[variant].width / 2
                x = rng.uniform(-28, 28)
                z = z0 + rng.uniform(12, 28)
                if all(abs(x - ox) - half - oh >= MIN_TOWER_GAP for ox, oz, oh in self.recent_towers if abs(z - oz) < TOWER_Z_WINDOW):
                    self.recent_towers.append((x, z, half))
                    world.add(Tower(x, z, kind, variant, infos[variant]))
                    break

    def _drones(self, world: World, z0: float, d: float) -> None:
        rng = self.rng
        count = 1 + int(rng.random() * (1.5 + d * 2))
        y = rng.uniform(PLAYER_Y_MIN + 1, PLAYER_Y_MAX - 2)
        for i in range(count):
            world.add(Drone(
                rng.uniform(-22, 22), y + rng.uniform(-3, 3), z0 + 10 + i * 7,
                amp=rng.uniform(5, 14), freq=rng.uniform(0.6, 1.4) * (0.8 + d), phase=rng.uniform(0, math.tau),
            ))

    def _crows(self, world: World, z0: float) -> None:
        rng = self.rng
        side = rng.choice((-1, 1))
        world.add(CrowFlock(
            side * 42.0, rng.uniform(PLAYER_Y_MIN + 1, PLAYER_Y_MAX - 3), z0 + rng.uniform(15, 35),
            vx=-side * rng.uniform(9, 15), count=rng.randint(4, 7), rng=random.Random(rng.random()),
        ))

    def _stars(self, world: World, z0: float, d: float) -> None:
        rng = self.rng
        if rng.random() > 0.62:
            return
        count = rng.randint(4, 7)
        x0 = rng.uniform(-24, 24)
        y0 = rng.uniform(PLAYER_Y_MIN + 1, PLAYER_Y_MAX - 3)
        curve = rng.uniform(-1.4, 1.4)
        lift = rng.uniform(-0.8, 0.8)
        for i in range(count):
            world.add(Star(x0 + curve * i * i * 0.6, y0 + lift * i, z0 + 8 + i * 4.2, i * 0.4))

    def _pickups(self, world: World, z0: float) -> None:
        rng = self.rng
        p = world.player
        sack_due = z0 - self.last_sack_z > 360
        if (p.gifts < 7 and rng.random() < 0.45) or (sack_due and rng.random() < 0.5):
            self.last_sack_z = z0
            world.add(Pickup("sack", rng.uniform(-22, 22), rng.uniform(PLAYER_Y_MIN + 1, PLAYER_Y_MAX - 4), z0 + 20, 0.0))
        if p.hearts < p.stats.max_hearts and rng.random() < 0.05:
            world.add(Pickup("heart", rng.uniform(-22, 22), rng.uniform(PLAYER_Y_MIN + 2, PLAYER_Y_MAX - 4), z0 + 30, 1.0))
