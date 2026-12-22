"""Progress and settings stored as JSON (save.json in the user data folder).

Writes are atomic: a temporary file followed by os.replace, so a crash while saving cannot corrupt the data.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, field, fields

from night_flight.config import SAVE_DIR, SAVE_FILE

NIGHT_COUNT = 6


@dataclass
class Settings:
    music_volume: float = 0.7
    sfx_volume: float = 0.85
    fullscreen: bool = False
    screen_shake: bool = True
    show_fps: bool = False
    first_person: bool = False


def _same_kind(value: object, default: object) -> bool:
    """Whether a value read from JSON can replace the default one. Lists and dicts hold only numbers."""
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, list):
        return isinstance(value, list) and all(_same_kind(v, 0) for v in value)
    if isinstance(default, dict):
        return isinstance(value, dict) and all(_same_kind(v, 0) for v in value.values())
    return isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value) < math.inf  # rejects NaN too


def _fill(target: SaveData | Settings, raw: object) -> None:
    """Copies the usable values from raw JSON; unknown keys and values of the wrong type are skipped."""
    if not isinstance(raw, dict):
        return
    for f in fields(target):
        current, value = getattr(target, f.name), raw.get(f.name)
        if isinstance(current, Settings):
            _fill(current, value)
        elif _same_kind(value, current):
            setattr(target, f.name, value)


@dataclass
class SaveData:
    stars: int = 0
    unlocked: int = 1                      # how many nights are available (1..6)
    ratings: list[int] = field(default_factory=lambda: [0] * NIGHT_COUNT)
    best_scores: list[int] = field(default_factory=lambda: [0] * NIGHT_COUNT)
    upgrades: dict[str, int] = field(default_factory=dict)
    endless_best: int = 0
    endless_best_distance: int = 0
    tutorial_done: bool = False
    settings: Settings = field(default_factory=Settings)

    # --- persistence ---------------------------------------------------------
    @classmethod
    def load(cls) -> SaveData:
        try:
            raw = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        data = cls()
        _fill(data, raw)
        data._normalize()
        return data

    def save(self) -> None:
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            tmp = SAVE_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, SAVE_FILE)
        except OSError:
            pass  # failing to save must not interrupt the game

    def _normalize(self) -> None:
        self.ratings = (list(self.ratings) + [0] * NIGHT_COUNT)[:NIGHT_COUNT]
        self.best_scores = (list(self.best_scores) + [0] * NIGHT_COUNT)[:NIGHT_COUNT]
        self.unlocked = max(1, min(NIGHT_COUNT, int(self.unlocked)))
        self.stars = max(0, int(self.stars))

    # --- progress --------------------------------------------------------------
    def upgrade_level(self, upgrade_id: str) -> int:
        return max(0, int(self.upgrades.get(upgrade_id, 0)))

    def record_night(self, index: int, score: int, rating: int, won: bool) -> bool:
        """Records the result of a night. Returns True if it is a new high score."""
        record = score > self.best_scores[index]
        self.best_scores[index] = max(self.best_scores[index], score)
        if won:
            self.ratings[index] = max(self.ratings[index], rating)
            self.unlocked = max(self.unlocked, min(NIGHT_COUNT, index + 2))
        return record
