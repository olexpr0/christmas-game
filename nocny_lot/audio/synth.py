"""Prosta synteza dźwięku w numpy: dzwonki, celesta, pady, bas, perkusja i szum filtrowany FFT.

Synteza addytywna: https://en.wikipedia.org/wiki/Additive_synthesis
Nieharmoniczne alikwoty dzwonu: https://en.wikipedia.org/wiki/Strike_tone
numpy.fft.rfft: https://numpy.org/doc/stable/reference/generated/numpy.fft.rfft.html
pygame.sndarray.make_sound: https://pyga.me/docs/ref/sndarray.html#pygame.sndarray.make_sound
"""
from __future__ import annotations

import numpy as np

SR = 44100
TAU = 2.0 * np.pi
Signal = np.ndarray


def set_sample_rate(rate: int) -> None:
    global SR
    SR = rate


def midi_to_freq(note: float) -> float:
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def _t(duration: float) -> np.ndarray:
    return np.arange(int(duration * SR), dtype=np.float64) / SR


def _attack(sig: Signal, attack: float) -> Signal:
    n = min(len(sig), max(1, int(attack * SR)))
    sig[:n] *= np.linspace(0.0, 1.0, n)
    return sig


def _release(sig: Signal, release: float) -> Signal:
    n = min(len(sig), max(1, int(release * SR)))
    sig[-n:] *= np.linspace(1.0, 0.0, n)
    return sig


def partials(freq: float, duration: float, spec: tuple[tuple[float, float, float], ...], attack: float = 0.003) -> Signal:
    """Suma sinusów: spec = ((mnożnik częstotliwości, amplituda, szybkość wygasania), ...)."""
    t = _t(duration)
    out = np.zeros_like(t)
    for ratio, amp, decay in spec:
        f = freq * ratio
        if f < SR / 2:
            out += amp * np.sin(TAU * f * t) * np.exp(-decay * t)
    return _release(_attack(out, attack), 0.02)


def bell(freq: float, duration: float = 1.8) -> Signal:
    return partials(freq, duration, ((1.0, 1.0, 2.2), (2.0, 0.55, 3.0), (2.76, 0.4, 4.2), (5.4, 0.22, 6.5), (8.93, 0.1, 9.0)))


def celesta(freq: float, duration: float = 1.2) -> Signal:
    return partials(freq, duration, ((1.0, 1.0, 3.2), (4.0, 0.22, 7.0), (10.0, 0.05, 14.0)))


def bass(freq: float, duration: float) -> Signal:
    sig = partials(freq, duration, ((1.0, 1.0, 1.2), (2.0, 0.35, 2.0), (3.0, 0.12, 3.0)), attack=0.01)
    return _release(sig, min(0.25, duration * 0.4))


def pad(freq: float, duration: float, brightness: int = 6) -> Signal:
    """Ciepły pad: piła z kilku harmonicznych w dwóch lekko rozstrojonych głosach (chorus)."""
    t = _t(duration)
    out = np.zeros_like(t)
    for detune in (0.997, 1.003):
        for n in range(1, brightness + 1):
            f = freq * detune * n
            if f < SR / 2:
                out += np.sin(TAU * f * t + n) / (n * 1.4)
    out *= 0.25
    return _release(_attack(out, min(0.5, duration * 0.3)), min(0.7, duration * 0.4))


def lead(freq: float, duration: float) -> Signal:
    """Miękki "kwadrat" z wibrato do kontrmelodii."""
    t = _t(duration)
    vib = 1.0 + 0.004 * np.sin(TAU * 5.2 * t) * np.clip(t * 2.0, 0, 1)
    out = sum(np.sin(TAU * freq * n * vib * t) / n for n in (1, 3, 5, 7))
    return _release(_attack(out * 0.5, 0.06), min(0.4, duration * 0.3))


def noise(duration: float, seed: int = 0) -> Signal:
    return np.random.default_rng(seed).uniform(-1.0, 1.0, int(duration * SR))


def band(sig: Signal, lo: float, hi: float) -> Signal:
    """Filtr pasmowy przez FFT (wystarczający dla krótkich efektów)."""
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(len(sig), 1.0 / SR)
    mask = np.clip((freqs - lo * 0.8) / (lo * 0.2 + 1e-9), 0, 1) * np.clip((hi * 1.25 - freqs) / (hi * 0.25 + 1e-9), 0, 1)
    return np.fft.irfft(spec * mask, len(sig))


def envelope(duration: float, attack: float, decay: float) -> np.ndarray:
    t = _t(duration)
    env = np.exp(-decay * t)
    n = max(1, int(attack * SR))
    env[:n] *= np.linspace(0, 1, min(n, len(env)))
    return env


def kick(duration: float = 0.35, start: float = 120.0, end: float = 42.0) -> Signal:
    t = _t(duration)
    freq = end + (start - end) * np.exp(-t * 28.0)
    phase = TAU * np.cumsum(freq) / SR
    return np.sin(phase) * np.exp(-t * 9.0)


def shaker(duration: float = 0.07, seed: int = 1) -> Signal:
    return band(noise(duration, seed), 5500, 12000) * envelope(duration, 0.004, 55.0)


def jingle(seed: int = 0, duration: float = 0.16) -> Signal:
    """Pojedynczy dzwonek sań: metaliczne alikwoty z szybkim wygasaniem."""
    rng = np.random.default_rng(seed)
    base = rng.uniform(2600, 3400)
    sig = partials(base, duration, ((1.0, 1.0, 26.0), (1.47, 0.7, 30.0), (2.09, 0.5, 34.0), (2.56, 0.3, 40.0)), attack=0.001)
    return sig + band(noise(duration, seed), 6000, 11000) * envelope(duration, 0.001, 60.0) * 0.4


class Track:
    """Bufor stereo z miksowaniem w czasie; opcjonalnie zapętlany (ogon nuty zawija się na początek)."""

    def __init__(self, duration: float, loop: bool = False, tail: float = 2.0) -> None:
        self.length = int(duration * SR)
        self.loop = loop
        self.buf = np.zeros((self.length + (0 if loop else int(tail * SR)), 2))

    def add(self, sig: Signal, at: float, gain: float = 1.0, pan: float = 0.0) -> None:
        start = int(at * SR)
        left, right = gain * np.cos((pan + 1) * np.pi / 4), gain * np.sin((pan + 1) * np.pi / 4)
        if self.loop:
            # Zapętlenie: dzielimy sygnał na kawałki mieszczące się w buforze.
            start %= self.length
            offset = 0
            while offset < len(sig):
                chunk = sig[offset : offset + self.length - start]
                self._mix(chunk, start, left, right)
                offset += len(chunk)
                start = 0
        else:
            self._mix(sig[: max(0, len(self.buf) - start)], start, left, right)

    def _mix(self, sig: Signal, start: int, left: float, right: float) -> None:
        end = start + len(sig)
        self.buf[start:end, 0] += sig * left
        self.buf[start:end, 1] += sig * right

    def render(self, peak: float = 0.85) -> np.ndarray:
        """Normalizacja do zadanego szczytu i miękkie przycięcie (tanh) bez zgrzytów."""
        buf = self.buf
        m = np.max(np.abs(buf)) or 1.0
        out = np.tanh(buf / m * 1.15) / np.tanh(1.15) * peak
        return (out * 32767).astype(np.int16)
