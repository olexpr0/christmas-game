"""Biblioteka grafik: buduje wszystkie sprite'y proceduralnie i rejestruje je w SpriteBank.

Sprite'y niezależne od nocy (postacie, przedmioty) powstają raz.
Sprite'y zależne od palety (domy, drzewa, wieże, niebo) są przebudowywane przy zmianie nocy.
transform.smoothscale i rotozoom: https://pyga.me/docs/ref/transform.html
mask.from_surface: https://pyga.me/docs/ref/mask.html#pygame.mask.from_surface
surfarray.pixels_alpha: https://pyga.me/docs/ref/surfarray.html#pygame.surfarray.pixels_alpha
Flagi mieszania (BLEND_RGB_MULT): https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

import pygame

from nocny_lot.art import characters, items, props
from nocny_lot.art.palette import NightPalette
from nocny_lot.art.sky import GroundRenderer, SkyRenderer
from nocny_lot.core.glow import GlowCache
from nocny_lot.core.sprites import SpriteBank

HOUSE_VARIANTS = 10
TREE_VARIANTS = 6
TOWER_VARIANTS = 4
SMOKE_VARIANTS = 3
SLEIGH_FRAMES = 4
SLEIGH_MAX_BANK = 24
SLEIGH_BANK_STEP = 3


@dataclass(slots=True)
class HouseInfo:
    width: float
    chimney_dx: float
    chimney_top: float
    roof_top: float


@dataclass(slots=True)
class TowerInfo:
    width: float
    height: float
    has_glow: bool


@dataclass
class PaletteArt:
    palette: NightPalette
    sky: SkyRenderer
    ground: GroundRenderer
    houses: list[dict[int, HouseInfo]] = field(default_factory=list)
    trees: list[tuple[float, bool]] = field(default_factory=list)
    towers: dict[str, list[TowerInfo]] = field(default_factory=dict)


class SleighSprites:
    """Klatki sań wstępnie obrócone o kąty przechyłu (rotozoom jest drogi w każdej klatce)."""

    def __init__(self) -> None:
        self.frames: dict[tuple[int, int], pygame.Surface] = {}
        for f in range(SLEIGH_FRAMES):
            base = characters.paint_sleigh_frame(f / SLEIGH_FRAMES)
            for angle in range(-SLEIGH_MAX_BANK, SLEIGH_MAX_BANK + 1, SLEIGH_BANK_STEP):
                self.frames[(f, angle)] = pygame.transform.rotozoom(base, angle, 1.0) if angle else base
        self.base_size = characters.paint_sleigh_frame(0).get_size()

    def get(self, frame: int, bank_deg: float) -> pygame.Surface:
        angle = round(bank_deg / SLEIGH_BANK_STEP) * SLEIGH_BANK_STEP
        angle = max(-SLEIGH_MAX_BANK, min(SLEIGH_MAX_BANK, angle))
        return self.frames[(frame % SLEIGH_FRAMES, angle)]


class ArtLibrary:
    def __init__(self) -> None:
        self.bank = SpriteBank()
        self.glows = GlowCache()
        self.sleigh = SleighSprites()
        self.vignette = build_vignette()
        self._build_static()
        self.current: PaletteArt | None = None
        self._palette_cache: dict[str, PaletteArt] = {}

    # --- sprite'y stałe ---------------------------------------------------------
    def _build_static(self) -> None:
        b = self.bank
        for f in range(items.STAR_SPIN_FRAMES):
            base, glow = items.paint_star(f / items.STAR_SPIN_FRAMES)
            b.add(f"star_{f}", base, 64.0, (0.5, 0.5))
            b.add(f"star_{f}_glow", glow, 64.0, (0.5, 0.5), emissive=True)
        for c in range(len(items.GIFT_COLORS)):
            for f, surf in enumerate(items.paint_gift(c)):
                b.add(f"gift_{c}_{f}", surf, 70.0, (0.5, 0.5))
        for name, painter in (("heart", items.paint_heart), ("sack", items.paint_sack), ("coal", items.paint_coal), ("snowball", items.paint_snowball)):
            base, glow = painter()
            b.add(name, base, base_ppm(name), (0.5, 0.5))
            b.add(f"{name}_glow", glow, base_ppm(name), (0.5, 0.5), emissive=True)
        for f in range(2):
            b.add(f"drone_{f}", characters.paint_drone(f), 44.0, (0.5, 0.6))
            b.add(f"crow_{f}", characters.paint_crow(f), 48.0, (0.5, 0.55))
        for f, throwing in enumerate((False, True)):
            surf = characters.paint_krampus(throwing)
            b.add(f"krampus_{f}", surf, 34.0, (0.5, 1.0))
            flash = pygame.mask.from_surface(surf).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
            b.add(f"krampus_{f}_flash", flash.convert_alpha(), 34.0, (0.5, 1.0))
        for i in range(SMOKE_VARIANTS):
            b.add(f"smoke_{i}", items.paint_smoke(i), 22.0, (0.5, 1.0))
        rng = random.Random(42)
        for i in range(3):
            b.add(f"cloud_{i}", items.paint_storm_cloud(rng), 14.0, (0.5, 0.5))
            b.add(f"bolt_{i}", items.paint_bolt(rng), 9.0, (0.5, 0.0), emissive=True)

    # --- sprite'y zależne od nocy ---------------------------------------------
    def use_palette(self, palette: NightPalette, roads: bool, seed: int = 1) -> PaletteArt:
        cached = self._palette_cache.get(palette.key)
        if cached is None or cached.ground.roads != roads:
            cached = self._build_palette(palette, roads, seed)
            self._palette_cache = {palette.key: cached}  # trzymamy tylko jedną paletę w pamięci
        self.current = cached
        self.bank.set_fog(palette.fog)
        self.bank.prewarm(self.bank.keys())
        return cached

    def _build_palette(self, palette: NightPalette, roads: bool, seed: int) -> PaletteArt:
        rng = random.Random(seed * 7919 + sum(map(ord, palette.key)))  # deterministycznie (hash() jest losowany)
        b = self.bank
        art = PaletteArt(palette, SkyRenderer(palette, self.glows, seed), GroundRenderer(palette, self.glows, roads))
        for i in range(HOUSE_VARIANTS):
            spec = props.random_house_spec(rng, palette)
            sides: dict[int, HouseInfo] = {}
            for side in (-1, 1):
                prop = props.paint_house(spec, side, palette)
                key = f"house_{i}_{side}"
                b.add(key, prop.base, prop.ppm, prop.anchor)
                if prop.glow is not None:
                    b.add(f"{key}_glow", prop.glow, prop.ppm, prop.anchor, emissive=True)
                    dim = prop.glow.copy()
                    dim.fill((80, 80, 80), special_flags=pygame.BLEND_RGB_MULT)
                    b.add(f"{key}_dim", dim, prop.ppm, prop.anchor, emissive=True)
                sides[side] = HouseInfo(prop.width, prop.chimney_dx, prop.chimney_top, prop.roof_top)
            art.houses.append(sides)
        for i in range(TREE_VARIANTS):
            lights = i % 2 == 0
            prop = props.paint_tree(rng, palette, lights)
            b.add(f"tree_{i}", prop.base, prop.ppm, prop.anchor)
            if prop.glow is not None:
                b.add(f"tree_{i}_glow", prop.glow, prop.ppm, prop.anchor, emissive=True)
            art.trees.append((prop.height, prop.glow is not None))
        for kind, painter in props.TOWER_PAINTERS.items():
            infos = []
            for i in range(TOWER_VARIANTS):
                prop = painter(rng, palette)
                key = f"tower_{kind}_{i}"
                b.add(key, prop.base, prop.ppm, prop.anchor)
                if prop.glow is not None:
                    b.add(f"{key}_glow", prop.glow, prop.ppm, prop.anchor, emissive=True)
                infos.append(TowerInfo(prop.width, prop.height, prop.glow is not None))
            art.towers[kind] = infos
        return art


def build_vignette() -> pygame.Surface:
    """Winieta: delikatne przyciemnienie rogów, które skupia wzrok na środku kadru."""
    import numpy as np

    from nocny_lot.config import INK, SCREEN_H, SCREEN_W

    lw, lh = SCREEN_W // 8, SCREEN_H // 8
    ys, xs = np.mgrid[0:lh, 0:lw].astype(np.float64)
    d = np.sqrt(((xs - lw / 2) / (lw / 2)) ** 2 + ((ys - lh / 2) / (lh / 2)) ** 2)
    alpha = (np.clip((d - 0.62) / 0.75, 0.0, 1.0) ** 1.5 * 160).astype(np.uint8)
    small = pygame.Surface((lw, lh), pygame.SRCALPHA)
    small.fill((*INK, 0))
    pygame.surfarray.pixels_alpha(small)[:] = alpha.T
    return pygame.transform.smoothscale(small, (SCREEN_W, SCREEN_H)).convert_alpha()


def base_ppm(name: str) -> float:
    return {"heart": 60.0, "sack": 56.0, "coal": 60.0, "snowball": 64.0}[name]
