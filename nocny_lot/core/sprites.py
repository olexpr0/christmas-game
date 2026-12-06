"""Bank sprite'ów z pamięcią podręczną skalowania i wtopioną mgłą.

Rzutowanie pseudo-3D wymaga rysowania każdego obiektu w innej skali co klatkę.
Wygładzone skalowanie jest drogie, więc skale są kwantowane do "kubełków", a wynik razem
z mgłą jest zapamiętywany. Na ekran trafia kubełek o skali tuż powyżej potrzebnej,
zmniejszony szybkim skalowaniem do dokładnego rozmiaru, więc obiekty rosną płynnie.

Kubełki są gęste tylko w strefie mgły (mgła zmienia się z odległością, więc musi być
liczona często). Bliżej mgły nie ma, wystarczą rzadkie kubełki: mniej pamięci i prawie
zero ponownych przeliczeń, gdy cache się zapełnia.

transform.smoothscale: https://pyga.me/docs/ref/transform.html#pygame.transform.smoothscale
transform.scale: https://pyga.me/docs/ref/transform.html#pygame.transform.scale
Surface.get_bounding_rect: https://pyga.me/docs/ref/surface.html#pygame.Surface.get_bounding_rect
surfarray.pixels3d: https://pyga.me/docs/ref/surfarray.html#pygame.surfarray.pixels3d
Surface.fill z flagami mieszania: https://pyga.me/docs/ref/surface.html#pygame.Surface.fill
Lista flag mieszania: https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import bisect
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import pygame

from nocny_lot.config import FOCAL, FOG_END, FOG_MAX, FOG_START
from nocny_lot.core.easing import clamp

MIN_PPM = 0.6
MAX_PPM = 160.0
FOG_FREE_PPM = FOCAL / FOG_START  # skala, od której obiekt jest bliżej niż początek mgły
FOG_STEP = 1.03                   # kubełki w strefie mgły (płynna mgła)
NEAR_STEP = 1.2                   # kubełki bez mgły (rozmiar i tak jest dociągany do dokładnego)
EXACT_SCALE_MIN_PX = 2            # mniejszą różnicę wysokości pomijamy: oszczędza skalowanie małych sprite'ów
PREWARM_PPM = 9.0  # do tej skali kubełki są liczone z góry przy ładowaniu nocy
MAX_CACHED_PIXELS = 350_000     # większe skale (obiekt tuż przy kamerze) rysujemy z wycinka, bez cache
CACHE_PIXEL_BUDGET = 90_000_000   # ok. 360 MB: powyżej usuwamy najdawniej używane skale (LRU)


def _build_buckets() -> list[float]:
    values = [MIN_PPM]
    while values[-1] < MAX_PPM:
        ppm = values[-1]
        values.append(ppm * (FOG_STEP if ppm < FOG_FREE_PPM else NEAR_STEP))
    return values


BUCKETS = _build_buckets()


@dataclass(slots=True)
class BaseSprite:
    surface: pygame.Surface
    ppm: float               # piksele na metr, w jakich narysowano sprite
    anchor: tuple[float, float]  # punkt zaczepienia jako ułamek szerokości/wysokości
    emissive: bool           # True: światło rysowane addytywnie (BLEND_RGB_ADD)


def _bucket(ppm: float) -> int:
    """Pierwszy kubełek o skali >= ppm: obraz z cache zawsze zmniejszamy, nigdy nie powiększamy."""
    return min(bisect.bisect_left(BUCKETS, ppm), len(BUCKETS) - 1)


def _content_rect(surface: pygame.Surface, emissive: bool) -> pygame.Rect:
    """Najmniejszy prostokąt z widoczną treścią (dla świateł: z niezerowym kolorem)."""
    if not emissive:
        return surface.get_bounding_rect()
    lit = pygame.surfarray.pixels3d(surface).max(axis=2) > 0  # układ [x][y]
    xs, ys = np.nonzero(lit.any(axis=1))[0], np.nonzero(lit.any(axis=0))[0]
    if not len(xs):
        return pygame.Rect(0, 0, 1, 1)
    return pygame.Rect(int(xs[0]), int(ys[0]), int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1))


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
        # Puste brzegi (przezroczyste albo czarne przy świetle) tylko spowalniają skalowanie
        # i blit, więc je obcinamy, a punkt zaczepienia przeliczamy względem wycinka.
        w, h = surface.get_size()
        rect = _content_rect(surface, emissive)
        if rect.size != (w, h):
            anchor = ((anchor[0] * w - rect.x) / rect.w, (anchor[1] * h - rect.y) / rect.h)
            surface = surface.subsurface(rect).copy()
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
        return self._cached(key, _bucket(ppm))

    def _cached(self, key: str, bucket: int) -> pygame.Surface:
        cache_key = (key, bucket)
        surf = self._cache.get(cache_key)
        if surf is None:
            surf = self._render(self._base[key], bucket)
            self._store(cache_key, surf)
        else:
            self._cache.move_to_end(cache_key)
        return surf

    def _render(self, base: BaseSprite, bucket: int) -> pygame.Surface:
        ppm = BUCKETS[bucket]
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
        bucket = _bucket(ppm)
        factor = BUCKETS[bucket] / base.ppm
        if bw * bh * factor * factor > MAX_CACHED_PIXELS:
            return self._draw_cropped(target, base, sx, sy, ppm)
        surf = self._cached(key, bucket)
        w, h = surf.get_size()
        # Dociągnięcie do dokładnego rozmiaru usuwa skoki wielkości (podskakiwanie budynków)
        # przy przejściu między kubełkami.
        exact_h = max(1, round(bh * ppm / base.ppm))
        if h - exact_h >= EXACT_SCALE_MIN_PX:
            w, h = max(1, round(bw * ppm / base.ppm)), exact_h
            surf = pygame.transform.scale(surf, (w, h))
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
        full.topleft = (round(sx - full.w * base.anchor[0]), round(sy - full.h * base.anchor[1]))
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
