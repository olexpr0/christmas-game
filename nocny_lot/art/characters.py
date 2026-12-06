"""Postacie: sanie Mikołaja (widok od tyłu), Krampus, jego drony i wrony.

pygame.Surface: https://pyga.me/docs/ref/surface.html
Funkcje trygonometryczne (galop, skrzydła): https://docs.python.org/3/library/math.html#trigonometric-functions
"""
from __future__ import annotations

import math

import pygame

from nocny_lot.art.paint import Painter, shade
from nocny_lot.config import SLEIGH_PPM

Color = tuple[int, int, int]

SANTA_RED = (196, 30, 52)
FUR = (244, 240, 236)
GOLD = (236, 184, 72)
REINDEER = (122, 80, 54)
ANTLER = (214, 186, 146)

SLEIGH_W, SLEIGH_H = 5.2, 5.4
SLEIGH_ANCHOR = (0.5, 0.74)  # środek kadłuba sań = pozycja gracza w świecie
LANTERN_OFFSET = (-1.75, -0.55)  # względem punktu zaczepienia [m]


def _reindeer(p: Painter, cx: float, cy: float, k: float, phase: float) -> None:
    """Renifer od tyłu w skali k, z galopującymi nogami (phase 0..1)."""
    body_w, body_h = 1.0 * k, 0.75 * k
    leg_len = 0.75 * k
    swing = math.sin(phase * math.tau) * 0.22 * k
    legs = ((-0.32, swing), (-0.12, -swing), (0.12, swing), (0.32, -swing))
    for lx, sw in legs:
        x = cx + lx * k
        p.line(shade(REINDEER, 0.65), (x, cy + body_h * 0.3), (x + sw * 0.4, cy + body_h * 0.3 + leg_len + sw * 0.3), 0.11 * k)
    # głowa z porożem (wystaje nad grzbietem)
    hx, hy = cx, cy - body_h * 0.55
    for side in (-1, 1):
        base_x = hx + side * 0.12 * k
        tip = (base_x + side * 0.45 * k, hy - 0.6 * k)
        p.polyline(ANTLER, [(base_x, hy), (base_x + side * 0.2 * k, hy - 0.3 * k), tip], 0.07 * k)
        p.line(ANTLER, (base_x + side * 0.2 * k, hy - 0.3 * k), (base_x + side * 0.05 * k, hy - 0.55 * k), 0.06 * k)
        p.ellipse(shade(REINDEER, 0.85), base_x + side * 0.1 * k - 0.1 * k, hy - 0.05 * k, 0.2 * k, 0.12 * k)
    p.ellipse(shade(REINDEER, 0.9), hx - 0.2 * k, hy - 0.15 * k, 0.4 * k, 0.42 * k)
    p.ellipse(REINDEER, cx - body_w / 2, cy - body_h / 2, body_w, body_h)
    p.ellipse(shade(REINDEER, 1.25), cx - body_w * 0.3, cy - body_h * 0.1, body_w * 0.6, body_h * 0.5)
    p.ellipse((236, 226, 214), cx - 0.12 * k, cy - body_h * 0.05, 0.24 * k, 0.22 * k)  # ogonek
    # uprząż z dzwonkiem
    p.rect((170, 36, 50), cx - body_w / 2, cy - body_h * 0.25, body_w, 0.12 * k)
    p.circle(GOLD, cx + body_w * 0.42, cy - body_h * 0.2, 0.09 * k)


def paint_sleigh_frame(phase: float) -> pygame.Surface:
    p = Painter(SLEIGH_W, SLEIGH_H, SLEIGH_PPM, bg=(150, 60, 70, 0))
    cx = SLEIGH_W / 2

    # Renifery: dalsza para wyżej i mniejsza, bo leci przed saniami (perspektywa).
    bob = math.sin(phase * math.tau) * 0.05
    for dx in (-0.42, 0.42):
        _reindeer(p, cx + dx, 0.95 + bob, 0.46, phase + 0.25)
    for dx in (-0.62, 0.62):
        _reindeer(p, cx + dx, 1.75 - bob, 0.66, phase)
    # Lejce
    for dx in (-0.62, 0.62):
        p.line(GOLD, (cx + dx * 0.4, 2.75), (cx + dx, 1.62), 0.04)
        p.line(GOLD, (cx + dx * 0.6, 1.55), (cx + dx * 0.68, 0.85), 0.03)

    # Worek z prezentami po prawej
    p.ellipse((30, 104, 74), cx + 0.25, 2.05, 1.5, 1.55)
    p.ellipse((44, 132, 92), cx + 0.45, 2.2, 0.8, 0.9)
    p.rect((222, 60, 84), cx + 0.55, 1.85, 0.55, 0.5, radius=0.06)
    p.rect(GOLD, cx + 0.79, 1.85, 0.08, 0.5)
    p.rect((90, 200, 230), cx + 0.15, 2.0, 0.42, 0.4, radius=0.05)
    p.line(GOLD, (cx + 0.5, 2.3), (cx + 1.5, 2.35), 0.07)

    # Mikołaj od tyłu
    p.ellipse(shade(SANTA_RED, 0.85), cx - 1.25, 2.4, 0.6, 0.35)  # rękawy
    p.ellipse(shade(SANTA_RED, 0.85), cx + 0.6, 2.4, 0.6, 0.35)
    p.ellipse(SANTA_RED, cx - 0.82, 2.15, 1.64, 1.55)
    p.ellipse(shade(SANTA_RED, 1.15), cx - 0.55, 2.3, 0.7, 0.9)
    p.ellipse(FUR, cx - 0.62, 2.0, 1.24, 0.38)  # kołnierz
    p.circle(shade(FUR, 0.9), cx, 1.85, 0.36)    # siwe włosy (widok od tyłu)
    p.ellipse(shade(FUR, 0.78), cx - 0.2, 1.95, 0.4, 0.24)
    p.ellipse(FUR, cx - 0.48, 1.62, 0.96, 0.32)  # otok czapki
    p.poly(SANTA_RED, [(cx - 0.44, 1.7), (cx + 0.44, 1.7), (cx + 0.15, 1.05), (cx + 0.62, 0.95)])
    p.circle(FUR, cx + 0.66, 0.95, 0.19)

    # Kadłub sań (tylny panel) ze złotymi zdobieniami
    body = [(cx - 1.75, 3.05), (cx + 1.75, 3.05), (cx + 1.55, 4.45), (cx - 1.55, 4.45)]
    p.poly(shade(SANTA_RED, 0.75), [(cx - 1.95, 2.85), (cx + 1.95, 2.85), (cx + 1.75, 3.15), (cx - 1.75, 3.15)])
    p.poly((176, 22, 46), body)
    p.poly((206, 38, 62), [(cx - 1.6, 3.15), (cx + 1.6, 3.15), (cx + 1.45, 4.25), (cx - 1.45, 4.25)])
    p.polyline(GOLD, [(cx - 1.95, 2.85), (cx + 1.95, 2.85)], 0.1)
    p.polyline(GOLD, [(cx - 1.55, 4.45), (cx + 1.55, 4.45)], 0.1)
    for side in (-1, 1):
        p.arc(GOLD, cx + side * 1.45, 3.35, 0.32, 0.0, math.tau * 0.8, 0.08)
        p.arc(GOLD, cx + side * 0.75, 3.75, 0.22, math.pi, math.pi * 2.6, 0.06)
    p.poly(GOLD, [(cx, 3.35), (cx + 0.22, 3.7), (cx, 4.05), (cx - 0.22, 3.7)])
    # Płozy
    for side in (-1, 1):
        x = cx + side * 1.3
        p.line(shade(GOLD, 0.8), (x, 4.45), (x, 4.95), 0.1)
        p.polyline(GOLD, [(x - 0.55, 4.98), (x + 0.55, 4.98)], 0.12)
        p.arc(GOLD, x - 0.55, 4.78, 0.2, math.pi * 0.5, math.pi * 1.5, 0.1)
    # Latarnia
    lx, ly = cx + LANTERN_OFFSET[0], SLEIGH_H * SLEIGH_ANCHOR[1] + LANTERN_OFFSET[1]
    p.line((60, 40, 30), (lx, ly - 0.45), (lx, 2.9), 0.06)
    p.rect((50, 36, 30), lx - 0.17, ly - 0.25, 0.34, 0.45, radius=0.05)
    p.rect((255, 214, 140), lx - 0.11, ly - 0.17, 0.22, 0.3)
    return p.finish()


def paint_krampus(throwing: bool) -> pygame.Surface:
    ppm = 34.0
    w, h = 7.0, 7.4
    p = Painter(w, h, ppm, bg=(40, 20, 26, 0))
    cx = w / 2
    fur, fur_dark = (54, 30, 36), (32, 18, 24)
    horn = (222, 206, 178)
    # Rogi
    for side in (-1, 1):
        pts = []
        for i in range(12):
            t = i / 11
            ang = math.pi * (0.9 - 1.2 * t) if side > 0 else math.pi * (0.1 + 1.2 * t)
            r = 1.5 - t * 0.9
            pts.append((cx + side * (0.5 + t * 1.3) + math.cos(ang) * r * 0.25 * side, 2.0 - t * 1.6 + math.sin(t * 3.0) * 0.2))
        p.polyline(horn, pts, 0.32)
        p.polyline(shade(horn, 0.75), pts[6:], 0.16)
    # Tułów i futro
    p.poly(fur_dark, [(cx - 2.4, 6.9), (cx - 1.9, 3.2), (cx, 2.4), (cx + 1.9, 3.2), (cx + 2.4, 6.9)])
    for i in range(9):
        t = i / 8
        p.poly(fur, [(cx - 2.3 + 4.6 * t - 0.35, 6.9), (cx - 2.3 + 4.6 * t, 7.35), (cx - 2.3 + 4.6 * t + 0.35, 6.9)])
    p.ellipse(fur, cx - 1.6, 3.4, 3.2, 3.0)
    # Łańcuch przez pierś
    for i in range(8):
        t = i / 7
        p.ellipse((150, 150, 160), cx - 1.6 + t * 3.2 - 0.17, 3.8 + t * 1.8 - 0.1, 0.34, 0.22, width=0.07)
    # Ramiona
    if throwing:
        p.polyline(fur, [(cx + 1.7, 3.6), (cx + 2.6, 2.6), (cx + 2.9, 1.4)], 0.65)
        p.circle((24, 20, 22), cx + 2.95, 1.15, 0.45)  # węgiel w dłoni
        p.circle((255, 110, 40), cx + 3.05, 1.05, 0.12)
    else:
        p.polyline(fur, [(cx + 1.7, 3.6), (cx + 2.6, 4.7), (cx + 2.7, 5.8)], 0.65)
    p.polyline(fur, [(cx - 1.7, 3.6), (cx - 2.6, 4.7), (cx - 2.8, 5.7)], 0.65)
    for side, (hx, hy) in ((-1, (cx - 2.8, 5.75)), (1, (cx + 2.7, 5.85) if not throwing else (cx + 2.9, 1.3))):
        for j in range(3):
            p.line((230, 220, 200), (hx + (j - 1) * 0.15, hy), (hx + (j - 1) * 0.2, hy + 0.35 * (1 if not (throwing and side > 0) else -1)), 0.07)
    # Głowa
    p.ellipse(fur_dark, cx - 1.05, 1.5, 2.1, 2.1)
    p.ellipse((70, 40, 46), cx - 0.6, 2.4, 1.2, 1.1)
    p.poly((200, 40, 70), [(cx - 0.18, 3.3), (cx + 0.18, 3.3), (cx + 0.05, 4.05)])  # jęzor
    p.poly((240, 230, 210), [(cx - 0.45, 3.1), (cx - 0.3, 3.35), (cx - 0.15, 3.1)])
    p.poly((240, 230, 210), [(cx + 0.45, 3.1), (cx + 0.3, 3.35), (cx + 0.15, 3.1)])
    for side in (-1, 1):
        p.ellipse((255, 60, 50), cx + side * 0.42 - 0.2, 2.15, 0.4, 0.22)
        p.ellipse((255, 220, 160), cx + side * 0.42 - 0.07, 2.19, 0.14, 0.12)
    return p.finish()


KRAMPUS_EYES = ((-0.42, -5.1), (0.42, -5.1))  # oczy względem dołu sprite'a [m]


def paint_drone(frame: int) -> pygame.Surface:
    ppm = 44.0
    w, h = 2.8, 1.4
    p = Painter(w, h, ppm, bg=(60, 60, 80, 0))
    cx = w / 2
    body = (44, 40, 56)
    # rotory (rozmyte)
    for side in (-1, 1):
        rx = cx + side * 1.0
        p.line((70, 70, 90), (cx + side * 0.4, 0.62), (rx, 0.42), 0.1)
        span = 0.75 if frame == 0 else 0.55
        p.ellipse((200, 205, 230, 110), rx - span / 2, 0.32, span, 0.16)
        p.circle((90, 90, 110), rx, 0.42, 0.07)
    p.ellipse(body, cx - 0.55, 0.45, 1.1, 0.7)
    p.ellipse(shade(body, 1.4), cx - 0.4, 0.5, 0.5, 0.22)
    for side in (-1, 1):  # różki
        p.poly((150, 30, 46), [(cx + side * 0.25, 0.55), (cx + side * 0.45, 0.18), (cx + side * 0.4, 0.58)])
    p.circle((40, 10, 16), cx, 0.83, 0.18)
    p.circle((255, 70, 70), cx, 0.83, 0.1)
    p.line((70, 70, 90), (cx - 0.3, 1.1), (cx - 0.45, 1.32), 0.06)
    p.line((70, 70, 90), (cx + 0.3, 1.1), (cx + 0.45, 1.32), 0.06)
    return p.finish()


def paint_crow(frame: int) -> pygame.Surface:
    ppm = 48.0
    w, h = 1.6, 1.0
    p = Painter(w, h, ppm, bg=(30, 30, 50, 0))
    cx, cy = w / 2, 0.55
    ink = (22, 22, 40)
    wing_y = 0.12 if frame == 0 else 0.85
    for side in (-1, 1):
        p.poly(ink, [(cx + side * 0.12, cy - 0.05), (cx + side * 0.78, wing_y), (cx + side * 0.6, cy + 0.08)])
    p.ellipse(ink, cx - 0.2, cy - 0.15, 0.4, 0.34)
    p.circle(ink, cx, cy - 0.2, 0.14)
    p.circle((255, 210, 80), cx + 0.05, cy - 0.23, 0.035)
    p.poly((80, 70, 60), [(cx - 0.05, cy - 0.16), (cx + 0.05, cy - 0.16), (cx, cy - 0.04)])
    return p.finish()
