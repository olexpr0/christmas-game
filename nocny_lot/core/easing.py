"""Interpolacje i funkcje wygładzania dla animacji, kamery i UI.

Krzywe wygładzania: https://easings.net/
"""
from __future__ import annotations

import math

Color = tuple[int, int, int]


def clamp(value: float, lo: float, hi: float) -> float:
    return lo if value < lo else hi if value > hi else value


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def inverse_lerp(a: float, b: float, value: float) -> float:
    return 0.0 if a == b else clamp((value - a) / (b - a), 0.0, 1.0)


def lerp_color(c1: Color, c2: Color, t: float) -> Color:
    t = clamp(t, 0.0, 1.0)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def scale_color(color: Color, factor: float) -> Color:
    return (
        int(clamp(color[0] * factor, 0, 255)),
        int(clamp(color[1] * factor, 0, 255)),
        int(clamp(color[2] * factor, 0, 255)),
    )


def damp(current: float, target: float, rate: float, dt: float) -> float:
    """Wygładzanie wykładnicze niezależne od liczby klatek na sekundę.

    Wyjaśnienie metody: https://www.rorydriscoll.com/2016/03/07/frame-rate-independent-damping-using-lerp/
    """
    return target + (current - target) * math.exp(-rate * dt)


def approach(value: float, target: float, step: float) -> float:
    if value < target:
        return min(value + step, target)
    return max(value - step, target)


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * clamp(t, 0.0, 1.0)) - 1.0) / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    t = clamp(t, 0.0, 1.0) - 1.0
    return t * t * ((overshoot + 1.0) * t + overshoot) + 1.0
