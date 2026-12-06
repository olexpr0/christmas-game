"""Palety kolorów nocy. Każda noc ma własne niebo, mgłę i charakter świateł.

dataclasses (frozen): https://docs.python.org/3/library/dataclasses.html
"""
from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class NightPalette:
    key: str
    sky_top: Color
    sky_mid: Color
    sky_horizon: Color
    fog: Color
    ground_near: Color
    ground_far: Color
    road: Color
    snow: Color
    snow_shade: Color
    walls: tuple[Color, ...]
    window_warm: Color
    window_glass: Color
    lamp: Color
    mountains: tuple[Color, Color]
    moon: Color
    accent: Color = (255, 201, 74)
    aurora: tuple[Color, ...] = ()
    skyline: bool = False
    neon: tuple[Color, ...] = ()
    star_density: int = 170


VILLAGE = NightPalette(
    key="village",
    sky_top=(6, 10, 34), sky_mid=(22, 34, 90), sky_horizon=(78, 92, 162),
    fog=(66, 80, 148),
    ground_near=(196, 210, 246), ground_far=(98, 112, 180), road=(150, 160, 214),
    snow=(232, 238, 255), snow_shade=(176, 192, 236),
    walls=((92, 82, 132), (74, 96, 140), (118, 86, 104), (86, 108, 124), (126, 104, 98), (100, 92, 120)),
    window_warm=(255, 176, 88), window_glass=(34, 40, 78), lamp=(255, 196, 120),
    mountains=((36, 46, 104), (54, 68, 132)), moon=(250, 246, 226),
)

RIVER_TOWN = NightPalette(
    key="river_town",
    sky_top=(12, 8, 38), sky_mid=(44, 32, 104), sky_horizon=(128, 96, 170),
    fog=(108, 84, 156),
    ground_near=(204, 202, 242), ground_far=(112, 98, 170), road=(158, 150, 210),
    snow=(236, 234, 255), snow_shade=(186, 178, 232),
    walls=((120, 74, 96), (88, 76, 130), (136, 98, 88), (78, 98, 120), (110, 84, 128), (140, 112, 96)),
    window_warm=(255, 170, 96), window_glass=(38, 30, 74), lamp=(255, 188, 130),
    mountains=((48, 36, 102), (72, 56, 128)), moon=(255, 240, 220),
)

PEAKS = NightPalette(
    key="peaks",
    sky_top=(16, 24, 48), sky_mid=(56, 72, 108), sky_horizon=(132, 148, 180),
    fog=(124, 140, 172),
    ground_near=(214, 224, 244), ground_far=(132, 146, 178), road=(170, 182, 214),
    snow=(240, 245, 255), snow_shade=(190, 204, 232),
    walls=((112, 82, 70), (96, 74, 66), (126, 96, 78), (88, 80, 84)),
    window_warm=(255, 184, 104), window_glass=(40, 46, 70), lamp=(255, 210, 150),
    mountains=((76, 90, 128), (104, 118, 154)), moon=(236, 242, 255),
    star_density=90,
)

METROPOLIS = NightPalette(
    key="metropolis",
    sky_top=(8, 4, 28), sky_mid=(40, 10, 72), sky_horizon=(130, 44, 128),
    fog=(92, 34, 108),
    ground_near=(196, 190, 236), ground_far=(96, 56, 140), road=(60, 48, 110),
    snow=(232, 228, 255), snow_shade=(170, 160, 226),
    walls=((70, 60, 110), (56, 72, 112), (92, 58, 104), (64, 64, 90)),
    window_warm=(255, 186, 120), window_glass=(26, 20, 60), lamp=(96, 236, 255),
    mountains=((40, 16, 70), (60, 24, 96)), moon=(255, 226, 250),
    skyline=True, neon=((96, 236, 255), (255, 84, 196), (255, 201, 74), (140, 120, 255)),
    star_density=70,
)

AURORA = NightPalette(
    key="aurora",
    sky_top=(2, 8, 26), sky_mid=(8, 36, 66), sky_horizon=(28, 88, 110),
    fog=(26, 78, 100),
    ground_near=(196, 232, 240), ground_far=(70, 120, 140), road=(140, 190, 210),
    snow=(230, 248, 255), snow_shade=(170, 214, 230),
    walls=((70, 96, 120), (96, 82, 126), (60, 110, 110), (110, 90, 100)),
    window_warm=(255, 186, 104), window_glass=(20, 40, 60), lamp=(170, 255, 220),
    mountains=((14, 46, 70), (26, 66, 92)), moon=(220, 255, 246),
    aurora=((60, 255, 170), (90, 170, 255), (190, 110, 255)),
    star_density=230,
)

KRAMPUS = NightPalette(
    key="krampus",
    sky_top=(10, 2, 14), sky_mid=(46, 10, 30), sky_horizon=(132, 40, 52),
    fog=(100, 30, 44),
    ground_near=(214, 196, 220), ground_far=(118, 60, 84), road=(170, 140, 176),
    snow=(240, 228, 240), snow_shade=(196, 170, 200),
    walls=((84, 52, 72), (70, 56, 86), (100, 60, 64), (60, 50, 70)),
    window_warm=(255, 150, 80), window_glass=(30, 14, 30), lamp=(255, 140, 100),
    mountains=((40, 10, 26), (64, 20, 38)), moon=(255, 120, 96),
    star_density=110,
)

PALETTES: dict[str, NightPalette] = {p.key: p for p in (VILLAGE, RIVER_TOWN, PEAKS, METROPOLIS, AURORA, KRAMPUS)}
