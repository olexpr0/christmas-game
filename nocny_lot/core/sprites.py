"""Bank sprite'ów z pamięcią podręczną skalowania i wtopioną mgłą.

Rzutowanie pseudo-3D wymaga rysowania każdego obiektu w innej skali co klatkę.
Skalowanie w locie jest drogie, więc skale są kwantowane do "kubełków", a wynik razem
z mgłą jest zapamiętywany. Kubełki są gęste dla dalekich (małych, wolno rosnących)
obiektów i rzadsze dla bliskich, które mijają kamerę w ułamku sekundy, więc skok
rozmiaru jest niezauważalny, a pamięć i liczba skalowań maleją wielokrotnie.

transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
Surface.fill z flagami mieszania: https://pyga.me/docs/ref/surface.html#pygame.Surface.fill
Lista flag mieszania: https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import bisect
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass

import pygame

from nocny_lot.config import FOCAL, FOG_END, FOG_MAX, FOG_START
from nocny_lot.core.easing import clamp

MIN_PPM = 0.6
MAX_PPM = 160.0
PREWARM_PPM = 9.0  # do tej skali kubełki są liczone z góry przy ładowaniu nocy
MAX_CACHED_PIXELS = 350_000     # większe skale (obiekt tuż przy kamerze) rysujemy z wycinka, bez cache
CACHE_PIXEL_BUDGET = 90_000_000   # ok. 360 MB: powyżej usuwamy najdawniej używane skale (LRU)


def _build_buckets() -> list[float]:
    values = [MIN_PPM]
    while values[-1] < MAX_PPM:
        ppm = values[-1]
        step = 1.03 if ppm < 10 else 1.05 if ppm < 30 else 1.08
        values.append(ppm * step)
    return values


BUCKETS = _build_buckets()
# Granice między kubełkami (średnia geometryczna sąsiadów) do szybkiego wyszukiwania bisect.
_EDGES = [(BUCKETS[i] * BUCKETS[i + 1]) ** 0.5 for i in range(len(BUCKETS) - 1)]


@dataclass(slots=True)
class BaseSprite:
    surface: pygame.Surface
    ppm: float               # piksele na metr, w jakich narysowano sprite
    anchor: tuple[float, float]  # punkt zaczepienia jako ułamek szerokości/wysokości
    emissive: bool           # True: światło rysowane addytywnie (BLEND_RGB_ADD)


def _bucket(ppm: float) -> int:
    return bisect.bisect_left(_EDGES, ppm)


def _bucket_ppm(bucket: int) -> float:
    return BUCKETS[bucket]


def fog_amount(distance: float) -> float:
    t = clamp((distance - FOG_START) / (FOG_END - FOG_START), 0.0, 1.0)
    return (t ** 1.15) * FOG_MAX


class SpriteBank:
    def __init__(self) -> None:
        self._base: dict[str, BaseSprite] = {}
        self._cache: OrderedDict[tuple[str, int], pygame.Surface] = OrderedDict()
        self._cache_pixels = 0
        self.fog_color: tuple[int, int, int] = (60, 70, 130)

    def __contains__(self, key: str) -> bool:
        return key in self._base

    def add(
        self,
        key: str,
        surface: pygame.Surface,
        ppm: float,
        anchor: tuple[float, float] = (0.5, 1.0),
        emissive: bool = False,
    ) -> None:
        self._base[key] = BaseSprite(surface, ppm, anchor, emissive)
        # Usuwamy stare wpisy tej samej nazwy (np. po zmianie palety nocy).
        for cache_key in [k for k in self._cache if k[0] == key]:
            self._evict(cache_key)

    def base(self, key: str) -> BaseSprite:
        return self._base[key]

    def set_fog(self, color: tuple[int, int, int]) -> None:
        if color != self.fog_color:
            self.fog_color = color
            self._clear_cache()

    def clear(self) -> None:
        self._base.clear()
        self._clear_cache()

    def _clear_cache(self) -> None:
        self._cache.clear()
        self._cache_pixels = 0

    def _store(self, cache_key: tuple[str, int], surf: pygame.Surface) -> None:
        self._cache[cache_key] = surf
        self._cache_pixels += surf.get_width() * surf.get_height()
        while self._cache_pixels > CACHE_PIXEL_BUDGET and len(self._cache) > 1:
            self._evict(next(iter(self._cache)))

    def _evict(self, cache_key: tuple[str, int]) -> None:
        surf = self._cache.pop(cache_key)
        self._cache_pixels -= surf.get_width() * surf.get_height()

    def keys(self) -> list[str]:
        return list(self._base)

    def prewarm(self, keys: Iterable[str], max_ppm: float = PREWARM_PPM) -> None:
        """Wylicza z góry małe skale (dalekie obiekty), żeby nie ciąć animacji w trakcie lotu."""
        last = _bucket(max_ppm)
        for key in keys:
            base = self._base[key]
            for bucket in range(last + 1):
                cache_key = (key, bucket)
                if cache_key not in self._cache:
                    self._store(cache_key, self._render(base, bucket))

    def get(self, key: str, ppm: float) -> pygame.Surface:
        bucket = _bucket(ppm)
        cache_key = (key, bucket)
        surf = self._cache.get(cache_key)
        if surf is None:
            surf = self._render(self._base[key], bucket)
            self._store(cache_key, surf)
        else:
            self._cache.move_to_end(cache_key)
        return surf

    def _render(self, base: BaseSprite, bucket: int) -> pygame.Surface:
        ppm = _bucket_ppm(bucket)
        factor = ppm / base.ppm
        w, h = base.surface.get_size()
        size = (max(1, round(w * factor)), max(1, round(h * factor)))
        surf = pygame.transform.smoothscale(base.surface, size) if size != (w, h) else base.surface.copy()

        fog = fog_amount(FOCAL / ppm)
        if fog > 0.01:
            keep = int(255 * (1.0 - fog))
            surf.fill((keep, keep, keep), special_flags=pygame.BLEND_RGB_MULT)
            if not base.emissive:
                # lerp(kolor, mgła, fog) = kolor*(1-fog) + mgła*fog
                fr, fg, fb = self.fog_color
                surf.fill((int(fr * fog), int(fg * fog), int(fb * fog)), special_flags=pygame.BLEND_RGB_ADD)
        return surf

    def draw(self, target: pygame.Surface, key: str, sx: float, sy: float, ppm: float) -> pygame.Rect:
        """Rysuje sprite tak, by jego punkt zaczepienia wypadł w (sx, sy)."""
        base = self._base[key]
        bw, bh = base.surface.get_size()
        factor = _bucket_ppm(_bucket(ppm)) / base.ppm
        if bw * bh * factor * factor > MAX_CACHED_PIXELS:
            return self._draw_cropped(target, base, sx, sy, ppm)
        surf = self.get(key, ppm)
        # Kubełek ma skalę "mniej więcej": przeskalowanie do dokładnego rozmiaru usuwa
        # skoki wielkości (podskakiwanie budynków) przy przejściu między kubełkami.
        size = (max(1, round(bw * ppm / base.ppm)), max(1, round(bh * ppm / base.ppm)))
        if surf.get_size() != size:
            surf = pygame.transform.scale(surf, size)
        w, h = size
        pos = (round(sx - w * base.anchor[0]), round(sy - h * base.anchor[1]))
        flags = pygame.BLEND_RGB_ADD if base.emissive else 0
        return target.blit(surf, pos, special_flags=flags)

    @staticmethod
    def _draw_cropped(target: pygame.Surface, base: BaseSprite, sx: float, sy: float, ppm: float) -> pygame.Rect:
        """Ogromna skala (obiekt mija kamerę): skalujemy tylko fragment widoczny na ekranie.

        Bez tego drapacz chmur tuż przy kamerze wymagałby obrazu ~2000x12000 px.
        Surface.subsurface: https://pyga.me/docs/ref/surface.html#pygame.Surface.subsurface
        """
        factor = ppm / base.ppm
        bw, bh = base.surface.get_size()
        full = pygame.Rect(0, 0, round(bw * factor), round(bh * factor))
        full.topleft = (int(sx - full.w * base.anchor[0]), int(sy - full.h * base.anchor[1]))
        visible = full.clip(target.get_clip())
        if visible.w <= 0 or visible.h <= 0:
            return visible
        src = pygame.Rect(
            int((visible.x - full.x) / factor), int((visible.y - full.y) / factor),
            max(1, int(visible.w / factor) + 2), max(1, int(visible.h / factor) + 2),
        ).clip(base.surface.get_rect())
        if src.w <= 0 or src.h <= 0:
            return visible
        part = pygame.transform.scale(base.surface.subsurface(src), (round(src.w * factor), round(src.h * factor)))
        pos = (full.x + round(src.x * factor), full.y + round(src.y * factor))
        flags = pygame.BLEND_RGB_ADD if base.emissive else 0
        return target.blit(part, pos, special_flags=flags)
