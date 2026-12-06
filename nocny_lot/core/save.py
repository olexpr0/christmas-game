"""Zapis postępu i ustawień w JSON (%APPDATA%/NocnyLot/save.json).

Zapis atomowy: plik tymczasowy, potem os.replace, żeby awaria w trakcie zapisu nie uszkodziła danych.
os.replace: https://docs.python.org/3/library/os.html#os.replace
dataclasses: https://docs.python.org/3/library/dataclasses.html
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields

from nocny_lot.config import SAVE_DIR, SAVE_FILE

NIGHT_COUNT = 6


@dataclass
class Settings:
    music_volume: float = 0.7
    sfx_volume: float = 0.85
    fullscreen: bool = False
    screen_shake: bool = True
    show_fps: bool = False
    first_person: bool = False


@dataclass
class SaveData:
    stars: int = 0
    unlocked: int = 1                      # ile nocy jest dostępnych (1..6)
    ratings: list[int] = field(default_factory=lambda: [0] * NIGHT_COUNT)
    best_scores: list[int] = field(default_factory=lambda: [0] * NIGHT_COUNT)
    upgrades: dict[str, int] = field(default_factory=dict)
    endless_best: int = 0
    endless_best_distance: int = 0
    tutorial_done: bool = False
    settings: Settings = field(default_factory=Settings)

    # --- trwałość ------------------------------------------------------------
    @classmethod
    def load(cls) -> "SaveData":
        try:
            raw = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        data = cls()
        known = {f.name for f in fields(cls)}
        for key, value in raw.items():
            if key == "settings" and isinstance(value, dict):
                setting_names = {f.name for f in fields(Settings)}
                data.settings = Settings(**{k: v for k, v in value.items() if k in setting_names})
            elif key in known:
                setattr(data, key, value)
        data._normalize()
        return data

    def save(self) -> None:
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            tmp = SAVE_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, SAVE_FILE)
        except OSError:
            pass  # brak możliwości zapisu nie może przerwać gry

    def _normalize(self) -> None:
        self.ratings = (list(self.ratings) + [0] * NIGHT_COUNT)[:NIGHT_COUNT]
        self.best_scores = (list(self.best_scores) + [0] * NIGHT_COUNT)[:NIGHT_COUNT]
        self.unlocked = max(1, min(NIGHT_COUNT, int(self.unlocked)))
        self.stars = max(0, int(self.stars))

    # --- logika postępu --------------------------------------------------------
    def upgrade_level(self, upgrade_id: str) -> int:
        return int(self.upgrades.get(upgrade_id, 0))

    def record_night(self, index: int, score: int, rating: int, won: bool) -> bool:
        """Zapisuje wynik nocy. Zwraca True, jeśli to nowy rekord."""
        record = score > self.best_scores[index]
        self.best_scores[index] = max(self.best_scores[index], score)
        if won:
            self.ratings[index] = max(self.ratings[index], rating)
            self.unlocked = max(self.unlocked, min(NIGHT_COUNT, index + 2))
        return record
