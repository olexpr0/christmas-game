"""Muzyka i efekty generowane z kodu.

Melodie pochodzą z utworów w domenie publicznej:
- "Cicha noc" (Franz Xaver Gruber, 1818): https://pl.wikipedia.org/wiki/Cicha_noc
- "Szczedryk" / "Carol of the Bells" (Mykoła Leontowycz, 1916): https://en.wikipedia.org/wiki/Carol_of_the_Bells
- "Jingle Bells" (James Lord Pierpont, 1857): https://en.wikipedia.org/wiki/Jingle_Bells
Aranżacje (bas, pady, perkusja, kontrmelodia) są autorskie.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

from nocny_lot.audio import synth as s
from nocny_lot.audio.synth import Track
from nocny_lot.audio.synth import midi_to_freq as hz

# --- Muzyka ---------------------------------------------------------------------

SILENT_NIGHT = [
    (67, 3), (69, 1), (67, 2), (64, 6), (67, 3), (69, 1), (67, 2), (64, 6),
    (74, 4), (74, 2), (71, 6), (72, 4), (72, 2), (67, 6),
    (69, 4), (69, 2), (72, 3), (71, 1), (69, 2), (67, 3), (69, 1), (67, 2), (64, 6),
    (69, 4), (69, 2), (72, 3), (71, 1), (69, 2), (67, 3), (69, 1), (67, 2), (64, 6),
    (74, 4), (74, 2), (77, 3), (74, 1), (71, 2), (72, 6), (76, 6),
    (72, 3), (67, 1), (64, 2), (67, 3), (65, 1), (62, 2), (60, 12),
]
SILENT_NIGHT_CHORDS = "CCCCGGCCFFCCFFCCGGCCCGCC"
CHORDS = {
    "C": (48, (60, 64, 67)),
    "G": (43, (59, 62, 65)),
    "F": (41, (60, 65, 69)),
    "Gm": (43, (62, 67, 70)),
    "F/": (41, (60, 65, 69)),
    "Eb": (39, (63, 67, 70)),
    "D": (38, (62, 66, 69)),
}


def menu_theme() -> Track:
    """Cicha noc jak pozytywka: celesta, ciepły pad i arpeggio w metrum 6/8."""
    eighth = 0.36
    bars = len(SILENT_NIGHT_CHORDS)
    track = Track(bars * 6 * eighth, loop=True)
    t = 0.0
    for note, length in SILENT_NIGHT:
        track.add(s.celesta(hz(note + 12), 1.6), t, 0.55)
        track.add(s.bell(hz(note), 1.2), t, 0.12, -0.2)
        t += length * eighth
    for bar, name in enumerate(SILENT_NIGHT_CHORDS):
        root, tones = CHORDS[name]
        start = bar * 6 * eighth
        track.add(s.pad(hz(root + 12), 6 * eighth + 0.4), start, 0.16, -0.3)
        for tone in tones:
            track.add(s.pad(hz(tone), 6 * eighth + 0.4, 4), start, 0.07, 0.3)
        track.add(s.bass(hz(root), 6 * eighth), start, 0.4)
        for i, tone in enumerate((tones[0], tones[1], tones[2], tones[1], tones[2], tones[1])):
            track.add(s.celesta(hz(tone), 0.8), start + i * eighth, 0.11, 0.5 if i % 2 else -0.5)
    return track


OSTINATO = ((70, 1.0), (69, 0.5), (70, 0.5), (67, 1.0))  # B♭ A B♭ G w metrum 3/4
FLIGHT_CHORDS = ("Gm", "Gm", "F/", "F/", "Eb", "Eb", "D", "D")
COUNTER = ((74, 6), (72, 6), (70, 6), (69, 6))


def flight_theme(beat: float = 0.34, intense: bool = False) -> Track:
    """Ostinato "Carol of the Bells" z napędzającym basem, shakerem i kontrmelodią."""
    bars = 16
    track = Track(bars * 3 * beat, loop=True)
    for bar in range(bars):
        start = bar * 3 * beat
        t = start
        for note, length in OSTINATO:
            track.add(s.bell(hz(note + (0 if not intense else -12)), 1.4), t, 0.42, -0.15)
            if bar >= 8 or intense:
                track.add(s.celesta(hz(note + 12), 0.9), t, 0.18, 0.35)
            t += length * beat
        root, tones = CHORDS[FLIGHT_CHORDS[bar % 8]]
        if bar % 2 == 0:
            track.add(s.pad(hz(root + 12), 6 * beat + 0.3), start, 0.12, -0.4)
            for tone in tones:
                track.add(s.pad(hz(tone - 12), 6 * beat + 0.3, 4), start, 0.06, 0.4)
        if intense:
            for i in range(6):
                track.add(s.bass(hz(root), beat * 0.48), start + i * beat * 0.5, 0.42 if i % 2 == 0 else 0.3)
        else:
            track.add(s.bass(hz(root), 2.6 * beat), start, 0.55)
            track.add(s.bass(hz(root + 7), 0.4 * beat), start + 2.5 * beat, 0.3)
        for i in range(6):
            track.add(s.shaker(0.07, bar * 6 + i), start + i * beat * 0.5, 0.18 if i % 2 else 0.3, 0.25)
        track.add(s.kick(), start, 0.5)
        if bar >= 8 or intense:
            track.add(s.kick(), start + 2 * beat, 0.32)
    for i, (note, length) in enumerate(COUNTER):
        at = (8 + i * 2) * 3 * beat
        track.add(s.lead(hz(note), length * beat), at, 0.11, 0.1)
        if intense:
            track.add(s.lead(hz(note - 12), length * beat), (i * 2) * 3 * beat, 0.09, -0.1)
    return track


def clear_fanfare() -> Track:
    """Refren "Jingle Bells" na dzwonkach: noc zaliczona."""
    q = 0.21
    melody = [(76, 1), (76, 1), (76, 2), (76, 1), (76, 1), (76, 2), (76, 1), (79, 1), (72, 1.5), (74, 0.5), (76, 4)]
    track = Track(sum(d for _, d in melody) * q + 0.4)
    t = 0.0
    for note, d in melody:
        track.add(s.bell(hz(note), 1.4), t, 0.5)
        track.add(s.celesta(hz(note + 12), 0.8), t, 0.25, 0.3)
        t += d * q
    for tone in (60, 64, 67, 72):
        track.add(s.bell(hz(tone), 2.2), t - 4 * q, 0.22, -0.3)
    for i in range(10):
        track.add(s.jingle(i), i * q * 0.9, 0.12, 0.5)
    return track


def fail_theme() -> Track:
    track = Track(2.6)
    for i, note in enumerate((69, 65, 62, 57)):
        track.add(s.bell(hz(note), 1.8), i * 0.36, 0.45)
    track.add(s.pad(hz(50), 2.2), 0.0, 0.25)
    track.add(s.pad(hz(57), 2.2, 4), 0.0, 0.15)
    return track


# --- Efekty ------------------------------------------------------------------

def _single(sig: np.ndarray, gain: float = 1.0, pan: float = 0.0, tail: float = 0.2) -> Track:
    track = Track(len(sig) / s.SR, tail=tail)
    track.add(sig, 0.0, gain, pan)
    return track


def sfx_throw() -> Track:
    d = 0.3
    env = np.sin(np.linspace(0, np.pi, int(d * s.SR))) ** 2
    return _single(s.band(s.noise(d, 3), 500, 2600) * env)


def sfx_deliver() -> Track:
    track = Track(1.6)
    track.add(s.bell(s.midi_to_freq(79), 1.5), 0.0, 0.6)
    track.add(s.bell(s.midi_to_freq(86), 1.4), 0.04, 0.45)
    track.add(s.celesta(s.midi_to_freq(91), 0.6), 0.1, 0.25)
    return track


def sfx_perfect() -> Track:
    track = sfx_deliver()
    for i, note in enumerate((91, 95, 98, 103)):
        track.add(s.celesta(s.midi_to_freq(note), 0.6), 0.12 + i * 0.05, 0.22, -0.4 + i * 0.25)
    return track


def sfx_star() -> Track:
    track = Track(0.6)
    track.add(s.celesta(s.midi_to_freq(88), 0.5), 0.0, 0.5)
    track.add(s.celesta(s.midi_to_freq(95), 0.5), 0.055, 0.4)
    return track


def sfx_crash() -> Track:
    track = Track(0.7)
    track.add(s.kick(0.4, 140, 38), 0.0, 1.0)
    track.add(s.band(s.noise(0.6, 9), 60, 1600) * s.envelope(0.6, 0.002, 7.0), 0.0, 0.8)
    track.add(s.bell(s.midi_to_freq(55), 0.6), 0.0, 0.2)
    return track


def sfx_boost() -> Track:
    track = Track(0.7)
    rng = np.random.default_rng(4)
    t = 0.0
    for i in range(7):
        track.add(s.jingle(i), t, 0.4, rng.uniform(-0.5, 0.5))
        t += rng.uniform(0.05, 0.09)
    return track


def sfx_snowball() -> Track:
    d = 0.14
    return _single(s.band(s.noise(d, 21), 700, 3200) * s.envelope(d, 0.004, 26.0), 0.7)


def sfx_knockdown() -> Track:
    track = Track(0.4)
    track.add(s.band(s.noise(0.25, 33), 300, 5000) * s.envelope(0.25, 0.001, 18.0), 0.0, 0.6)
    t = np.arange(int(0.18 * s.SR)) / s.SR
    freq = 880 * np.exp(-t * 6)
    track.add(np.sign(np.sin(2 * np.pi * np.cumsum(freq) / s.SR)) * np.exp(-t * 14) * 0.3, 0.0, 0.5)
    return track


def sfx_heart() -> Track:
    track = Track(1.0)
    for i, note in enumerate((84, 88, 91, 96)):
        track.add(s.celesta(s.midi_to_freq(note), 0.8), i * 0.07, 0.4)
    return track


def sfx_sack() -> Track:
    track = Track(0.8)
    d = 0.3
    rustle = s.band(s.noise(d, 41), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(np.linspace(0, 40, int(d * s.SR))))) * s.envelope(d, 0.01, 6)
    track.add(rustle, 0.0, 0.5)
    track.add(s.bell(s.midi_to_freq(84), 0.8), 0.1, 0.4)
    return track


def sfx_lightning() -> Track:
    track = Track(1.8)
    track.add(s.noise(0.06, 51) * s.envelope(0.06, 0.0005, 40), 0.0, 1.0)
    track.add(s.band(s.noise(1.7, 52), 25, 260) * s.envelope(1.7, 0.05, 2.2), 0.02, 1.2)
    return track


def sfx_warn() -> Track:
    track = Track(0.35)
    for i in range(2):
        track.add(s.partials(1760, 0.12, ((1.0, 1.0, 30.0),)), i * 0.13, 0.35)
    return track


def sfx_ui_move() -> Track:
    return _single(s.partials(1500, 0.05, ((1.0, 1.0, 70.0), (2.0, 0.3, 90.0))), 0.4)


def sfx_ui_select() -> Track:
    return _single(s.bell(s.midi_to_freq(84), 0.7), 0.5)


def sfx_ui_back() -> Track:
    return _single(s.bell(s.midi_to_freq(72), 0.6), 0.45)


def sfx_buy() -> Track:
    track = Track(0.9)
    for i, note in enumerate((84, 88, 91, 96)):
        track.add(s.bell(s.midi_to_freq(note), 0.7), i * 0.06, 0.35)
    return track


def sfx_deny() -> Track:
    t = np.arange(int(0.18 * s.SR)) / s.SR
    return _single(np.sign(np.sin(2 * np.pi * 110 * t)) * np.exp(-t * 12) * 0.4, 0.5)


def sfx_combo(level: int) -> Callable[[], Track]:
    def make() -> Track:
        note = (79, 83, 86, 91, 95)[level - 1]
        track = Track(0.9)
        track.add(s.bell(s.midi_to_freq(note), 0.8), 0.0, 0.45)
        track.add(s.bell(s.midi_to_freq(note + 7), 0.8), 0.06, 0.3)
        return track
    return make


def sfx_laugh() -> Track:
    track = Track(1.4)
    for i in range(4):
        d = 0.22
        t = np.arange(int(d * s.SR)) / s.SR
        f = 92 - i * 6
        growl = sum(np.sin(2 * np.pi * f * n * t * (1 + 0.02 * np.sin(2 * np.pi * 28 * t))) / n for n in range(1, 8))
        track.add(growl * np.sin(np.linspace(0, np.pi, len(t))) * 0.4, i * 0.26, 0.7)
        track.add(s.band(s.noise(d, 60 + i), 200, 1200) * np.sin(np.linspace(0, np.pi, len(t))), i * 0.26, 0.25)
    return track


def sfx_coal() -> Track:
    d = 0.4
    env = np.sin(np.linspace(0, np.pi, int(d * s.SR)))
    return _single(s.band(s.noise(d, 71), 120, 900) * env, 0.8)


def sfx_boss_hit() -> Track:
    track = Track(0.5)
    track.add(s.kick(0.25, 200, 70), 0.0, 0.7)
    track.add(s.bell(s.midi_to_freq(62), 0.4), 0.0, 0.3)
    return track


def sfx_miss() -> Track:
    d = 0.22
    return _single(s.band(s.noise(d, 81), 150, 1400) * s.envelope(d, 0.01, 14.0), 0.5)


MUSIC: dict[str, Callable[[], Track]] = {
    "menu": menu_theme,
    "flight": flight_theme,
    "boss": lambda: flight_theme(beat=0.29, intense=True),
}

SFX: dict[str, Callable[[], Track]] = {
    "throw": sfx_throw,
    "deliver": sfx_deliver,
    "perfect": sfx_perfect,
    "star": sfx_star,
    "crash": sfx_crash,
    "boost": sfx_boost,
    "snowball": sfx_snowball,
    "knockdown": sfx_knockdown,
    "heart": sfx_heart,
    "sack": sfx_sack,
    "lightning": sfx_lightning,
    "warn": sfx_warn,
    "ui_move": sfx_ui_move,
    "ui_select": sfx_ui_select,
    "ui_back": sfx_ui_back,
    "buy": sfx_buy,
    "deny": sfx_deny,
    "laugh": sfx_laugh,
    "coal": sfx_coal,
    "boss_hit": sfx_boss_hit,
    "miss": sfx_miss,
    "clear": clear_fanfare,
    "fail": fail_theme,
    **{f"combo_{i}": sfx_combo(i) for i in range(1, 6)},
}
