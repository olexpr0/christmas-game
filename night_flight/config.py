"""Global game constants: screen, pseudo-3D camera, physics and design tokens."""
from __future__ import annotations

import os
from pathlib import Path

TITLE = "Night Flight"
VERSION = "1.0.0"

# --- screen ------------------------------------------------------------------
SCREEN_W, SCREEN_H = 1280, 720
SCREEN_SIZE = (SCREEN_W, SCREEN_H)
CENTER_X = SCREEN_W // 2
FPS = 60
MAX_DT = 1.0 / 30.0  # longer frames are clamped so that physics never jumps

# --- pseudo-3D camera (2.5D: 2D sprites scaled by perspective) -------------
HORIZON_Y = 250          # horizon line on the screen [px]
FOCAL = 700.0            # focal length of the projection [px]
CAM_BACK = 13.0          # camera distance behind the sleigh [m]
CAM_UP = 3.2             # camera height above the sleigh [m]
FP_BACK = 1.0            # first-person view: the camera sits on the sleigh [m]
FP_UP = 0.9
NEAR_PLANE = 1.5         # objects closer than this are not drawn [m]
DRAW_DISTANCE = 300.0    # draw distance [m]
FOG_START = 55.0
FOG_END = 290.0
FOG_MAX = 0.88

# --- sprites -----------------------------------------------------------------
BASE_PPM = 56.0          # pixels per meter of the base sprites
SUPERSAMPLE = 2          # draw at 2x and scale down (antialiasing)
SLEIGH_PPM = FOCAL / CAM_BACK  # the sleigh is always at the same distance from the camera

# --- world -------------------------------------------------------------------
ROADS_X = (-20.0, 0.0, 20.0)
HOUSE_LANES = (-27.0, -13.5, -6.5, 6.5, 13.5, 27.0)
CHUNK_LEN = 40.0
PLAYER_X_LIMIT = 30.0
PLAYER_Y_MIN, PLAYER_Y_MAX = 14.0, 34.0

# --- physics -----------------------------------------------------------------
GRAVITY = 26.0
THROW_UP = 3.0
THROW_FORWARD = 22.0
CHIMNEY_RADIUS = 1.6       # physical radius of the chimney mouth used for hit tests [m]
PERFECT_RADIUS = 1.0       # aiming error below which a throw counts as "Perfect!" [m]
REFERENCE_CHIMNEY_Y = 10.5
SNOWBALL_SPEED = 75.0

# --- design tokens (see docs/DESIGN.md) -------------------------------------
INK = (14, 20, 48)
DUSK = (31, 42, 92)
SNOW = (232, 238, 255)
MUTED = (150, 162, 205)
STAR_GOLD = (255, 201, 74)
CUTOUT_RED = (232, 54, 79)
FIR_GREEN = (47, 191, 143)
WINDOW_WARM = (255, 178, 92)
BLACK = (0, 0, 0)

# --- files -------------------------------------------------------------------
SAVE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "NightFlight"
SAVE_FILE = SAVE_DIR / "save.json"
AUDIO_CACHE_DIR = SAVE_DIR / "audio_cache"
