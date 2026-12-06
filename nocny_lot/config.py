"""Globalne stałe gry: ekran, kamera pseudo-3D, fizyka i tokeny designu.

Zmienna %APPDATA%: https://learn.microsoft.com/en-us/windows/deployment/usmt/usmt-recognized-environment-variables
pathlib: https://docs.python.org/3/library/pathlib.html
"""
from __future__ import annotations

import os
from pathlib import Path

TITLE = "Nocny lot"
VERSION = "1.0.0"

# --- Ekran -------------------------------------------------------------------
SCREEN_W, SCREEN_H = 1280, 720
SCREEN_SIZE = (SCREEN_W, SCREEN_H)
CENTER_X = SCREEN_W // 2
FPS = 60
MAX_DT = 1.0 / 30.0  # dłuższe klatki są przycinane, żeby fizyka nie "przeskakiwała"

# --- Kamera pseudo-3D (2.5D: sprite'y 2D skalowane perspektywą) ------------
HORIZON_Y = 250          # linia horyzontu na ekranie [px]
FOCAL = 700.0            # ogniskowa rzutowania [px]
CAM_BACK = 13.0          # odległość kamery za saniami [m]
CAM_UP = 3.2             # wysokość kamery nad saniami [m]
FP_BACK = 1.0            # widok z pierwszej osoby: kamera na koźle sań [m]
FP_UP = 0.9
NEAR_PLANE = 1.5         # obiekty bliżej niż to nie są rysowane [m]
DRAW_DISTANCE = 300.0    # zasięg rysowania [m]
FOG_START = 55.0
FOG_END = 290.0
FOG_MAX = 0.88

# --- Sprite'y ----------------------------------------------------------------
BASE_PPM = 56.0          # piksele na metr dla bazowych sprite'ów
SUPERSAMPLE = 2          # rysujemy 2x większe i skalujemy w dół (antyaliasing)
SLEIGH_PPM = FOCAL / CAM_BACK  # sanie zawsze są w tej samej odległości od kamery

# --- Świat -------------------------------------------------------------------
ROADS_X = (-20.0, 0.0, 20.0)
HOUSE_LANES = (-27.0, -13.5, -6.5, 6.5, 13.5, 27.0)
CHUNK_LEN = 40.0
PLAYER_X_LIMIT = 30.0
PLAYER_Y_MIN, PLAYER_Y_MAX = 14.0, 34.0

# --- Fizyka ------------------------------------------------------------------
GRAVITY = 26.0
THROW_UP = 3.0
THROW_FORWARD = 22.0
CHIMNEY_RADIUS = 1.6       # fizyczny promień wylotu komina przy sprawdzaniu trafienia [m]
PERFECT_RADIUS = 1.0       # błąd celowania, poniżej którego rzut jest "Idealnie!" [m]
REFERENCE_CHIMNEY_Y = 10.5
SNOWBALL_SPEED = 75.0

# --- Tokeny designu (patrz docs/DESIGN.md) ----------------------------------
INK = (14, 20, 48)
DUSK = (31, 42, 92)
SNOW = (232, 238, 255)
MUTED = (150, 162, 205)
STAR_GOLD = (255, 201, 74)
CUTOUT_RED = (232, 54, 79)
FIR_GREEN = (47, 191, 143)
WINDOW_WARM = (255, 178, 92)
BLACK = (0, 0, 0)

# --- Pliki -------------------------------------------------------------------
SAVE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "NocnyLot"
SAVE_FILE = SAVE_DIR / "save.json"
AUDIO_CACHE_DIR = SAVE_DIR / "audio_cache"
