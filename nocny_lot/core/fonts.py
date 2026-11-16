"""Typografia: Bahnschrift do liczb i tytułów, Segoe UI do tekstu.

pygame.font.Font: https://pyga.me/docs/ref/font.html#pygame.font.Font
pygame.font.match_font: https://pyga.me/docs/ref/font.html#pygame.font.match_font
"""
from __future__ import annotations

from collections import OrderedDict

import pygame

Color = tuple[int, int, int]

# Rola -> lista kandydatów (pierwszy znaleziony wygrywa).
FONT_ROLES: dict[str, tuple[str, ...]] = {
    "display": ("bahnschrift", "segoeui", "arial"),
    "body": ("segoeui", "arial"),
    "body_bold": ("segoeuisemibold", "seguisb", "segoeuibold", "arial"),
}

TEXT_CACHE_LIMIT = 600


class Typography:
    def __init__(self) -> None:
        self._paths: dict[str, str | None] = {role: self._find(names) for role, names in FONT_ROLES.items()}
        self._fonts: dict[tuple[str, int], pygame.font.Font] = {}
        self._texts: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    @staticmethod
    def _find(names: tuple[str, ...]) -> str | None:
        for name in names:
            path = pygame.font.match_font(name)
            if path:
                return path
        return None

    def font(self, size: int, role: str = "display") -> pygame.font.Font:
        key = (role, size)
        font = self._fonts.get(key)
        if font is None:
            font = pygame.font.Font(self._paths.get(role), size)
            self._fonts[key] = font
        return font

    def render(self, text: str, size: int, color: Color, role: str = "display") -> pygame.Surface:
        """Renderuje tekst z pamięcią podręczną LRU (HUD rysuje te same napisy co klatkę)."""
        key = (text, size, color, role)
        surf = self._texts.get(key)
        if surf is not None:
            self._texts.move_to_end(key)
            return surf
        surf = self.font(size, role).render(text, True, color)
        self._texts[key] = surf
        if len(self._texts) > TEXT_CACHE_LIMIT:
            self._texts.popitem(last=False)
        return surf

    def draw(
        self,
        target: pygame.Surface,
        text: str,
        size: int,
        color: Color,
        pos: tuple[float, float],
        role: str = "display",
        align: str = "left",
        shadow: bool = True,
        alpha: int = 255,
    ) -> pygame.Rect:
        surf = self.render(text, size, color, role)
        rect = surf.get_rect()
        x, y = pos
        if align == "center":
            rect.midtop = (int(x), int(y))
        elif align == "right":
            rect.topright = (int(x), int(y))
        else:
            rect.topleft = (int(x), int(y))
        if shadow:
            shade = self.render(text, size, (6, 8, 22), role)
            shade.set_alpha(int(alpha * 0.55))
            target.blit(shade, rect.move(0, max(1, size // 18)))
        if alpha < 255:
            surf = surf.copy()
            surf.set_alpha(alpha)
        target.blit(surf, rect)
        return rect

    def size(self, text: str, size: int, role: str = "display") -> tuple[int, int]:
        return self.font(size, role).size(text)
