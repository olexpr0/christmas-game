"""Audio manager: renders sounds and music (or loads them from the cache) and plays them at the volume from the settings.

Rendered tracks are stored as WAV files in the audio_cache folder next to the save file,
so later launches start right away.
"""
from __future__ import annotations

import io
import os
import wave
from collections.abc import Callable

import pygame

from night_flight.audio import compositions, synth
from night_flight.config import AUDIO_CACHE_DIR, VERSION

MUSIC_CHANNELS = 2
TOTAL_CHANNELS = 28
CACHE_TAG = f"v{VERSION}-3"


class AudioManager:
    def __init__(self, music_volume: float, sfx_volume: float) -> None:
        init = pygame.mixer.get_init()
        self.enabled = init is not None
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music: dict[str, pygame.mixer.Sound] = {}
        self.music_volume = music_volume
        self.sfx_volume = sfx_volume
        self.current_music: str | None = None
        self._music_slot = 0
        if self.enabled:
            synth.set_sample_rate(init[0])
            pygame.mixer.set_num_channels(TOTAL_CHANNELS)
            pygame.mixer.set_reserved(MUSIC_CHANNELS)
            self._music_channels = [pygame.mixer.Channel(i) for i in range(MUSIC_CHANNELS)]

    # --- loading ---------------------------------------------------------------
    def load(self, progress: Callable[[float], None] | None = None) -> None:
        if not self.enabled:
            return
        jobs = [("sfx", name, fn) for name, fn in compositions.SFX.items()] + [("music", name, fn) for name, fn in compositions.MUSIC.items()]
        for i, (kind, name, fn) in enumerate(jobs):
            sound = self._load_or_render(f"{kind}_{name}", fn)
            (self.sounds if kind == "sfx" else self.music)[name] = sound
            if progress:
                progress((i + 1) / len(jobs))

    def _load_or_render(self, key: str, fn: Callable[[], synth.Track]) -> pygame.mixer.Sound:
        path = AUDIO_CACHE_DIR / f"{key}_{CACHE_TAG}_{synth.SR}.wav"
        if path.exists():
            try:
                return pygame.mixer.Sound(str(path))
            except pygame.error:
                pass
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(synth.SR)
            wav.writeframes(fn().render().tobytes())
        data = buffer.getvalue()
        try:
            AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, path)  # atomic, so an interrupted launch cannot leave a cut-off sound in the cache
        except OSError:
            pass
        # Loaded as a WAV file so that the mixer converts it to the speaker layout (mono, stereo, 5.1 and so on).
        return pygame.mixer.Sound(io.BytesIO(data))

    # --- playback -------------------------------------------------------------
    def play(self, name: str, volume: float = 1.0, pan: float = 0.0) -> None:
        if not self.enabled or self.sfx_volume <= 0:
            return
        sound = self.sounds.get(name)
        if sound is None:
            return
        channel = sound.play()
        if channel is not None:
            v = max(0.0, min(1.0, volume * self.sfx_volume))
            pan = max(-1.0, min(1.0, pan))
            channel.set_volume(v * min(1.0, 1.0 - pan), v * min(1.0, 1.0 + pan))

    def play_music(self, name: str, fade_ms: int = 900) -> None:
        if not self.enabled or name == self.current_music:
            return
        sound = self.music.get(name)
        if sound is None:
            return
        old = self._music_channels[self._music_slot]
        old.fadeout(fade_ms)
        self._music_slot = (self._music_slot + 1) % MUSIC_CHANNELS
        channel = self._music_channels[self._music_slot]
        channel.play(sound, loops=-1, fade_ms=fade_ms)
        channel.set_volume(self.music_volume)  # play() resets the channel volume, so it is set afterwards
        self.current_music = name

    def stop_music(self, fade_ms: int = 600) -> None:
        if not self.enabled:
            return
        for channel in self._music_channels:
            channel.fadeout(fade_ms)
        self.current_music = None

    def set_volumes(self, music: float, sfx: float) -> None:
        self.music_volume, self.sfx_volume = music, sfx
        if self.enabled:
            for channel in self._music_channels:
                channel.set_volume(music)
