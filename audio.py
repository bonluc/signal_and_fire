# ─────────────────────────────────────────────────────────────
#  audio.py  —  All game sounds + background soundtrack
#
#  SFX: load WAV from assets/ or synthesise fallback
#  Soundtrack: pygame.mixer.music (separate streaming channel,
#              loops automatically, plays in game modes only)
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import math
import os
import random

import pygame
import config

_FADEOUT_MS = 0   # morse tone fadeout on key-release (ms)


def _load_or(path: str, fallback_fn) -> pygame.mixer.Sound:
    if os.path.isfile(path):
        try:
            snd = pygame.mixer.Sound(path)
            print(f"[audio] Loaded SFX: {path}")
            return snd
        except Exception as exc:
            print(f"[audio] Could not load {path}: {exc}")
    print(f"[audio] Synthesising fallback for: {path}")
    return fallback_fn()


# ── Fallback synthesisers ─────────────────────────────────────

def _synth_morse_tone() -> pygame.mixer.Sound:
    freq = config.MORSE_BEEP_FREQ
    sr   = 44100
    n    = sr // freq
    buf  = bytearray(n * 2)
    for i in range(n):
        val = int(28000 * math.sin(2 * math.pi * i / n))
        buf[i * 2]     = val & 0xFF
        buf[i * 2 + 1] = (val >> 8) & 0xFF
    return pygame.mixer.Sound(buffer=bytes(buf))


def _synth_cannon() -> pygame.mixer.Sound:
    sr, dur_ms = 44100, 380
    n   = int(sr * dur_ms / 1000)
    buf = bytearray(n * 2)
    for i in range(n):
        t         = i / sr
        env       = math.exp(-t * 18.0)
        freq_thud = 120.0 * math.exp(-t * 12.0) + 40.0
        thud      = math.sin(2 * math.pi * freq_thud * t)
        noise     = random.uniform(-1.0, 1.0) * math.exp(-t * 80.0)
        attack    = min(1.0, i / max(1, int(sr * 0.005)))
        sample    = (thud * 0.7 + noise * 0.5) * env * attack
        val       = max(-32767, min(32767, int(sample * 28000)))
        buf[i * 2]     = val & 0xFF
        buf[i * 2 + 1] = (val >> 8) & 0xFF
    return pygame.mixer.Sound(buffer=bytes(buf))


def _synth_explosion() -> pygame.mixer.Sound:
    sr, dur_ms   = 44100, 900
    n            = int(sr * dur_ms / 1000)
    buf          = bytearray(n * 2)
    rumble_freqs = [55.0, 80.0, 110.0, 160.0]
    for i in range(n):
        t      = i / sr
        attack = min(1.0, i / max(1, int(sr * 0.008)))
        env    = math.exp(-t * 4.5) * attack
        noise  = random.uniform(-1.0, 1.0)
        rumble = sum(
            math.sin(2 * math.pi * f * t) * math.exp(-t * (2.0 + j * 1.5))
            for j, f in enumerate(rumble_freqs)
        ) / len(rumble_freqs)
        sample = (noise * 0.6 + rumble * 0.55) * env
        val    = max(-32767, min(32767, int(sample * 30000)))
        buf[i * 2]     = val & 0xFF
        buf[i * 2 + 1] = (val >> 8) & 0xFF
    return pygame.mixer.Sound(buffer=bytes(buf))


# ── AudioManager ─────────────────────────────────────────────

class AudioManager:
    def __init__(self) -> None:
        self._morse:     pygame.mixer.Sound | None = None
        self._cannon:    pygame.mixer.Sound | None = None
        self._explosion: pygame.mixer.Sound | None = None
        self._soundtrack_loaded = False
        self._load_all()

    def _load_all(self) -> None:
        self._morse     = _load_or(config.MORSE_SOUND_FILE,     _synth_morse_tone)
        self._cannon    = _load_or(config.CANNON_SOUND_FILE,    _synth_cannon)
        self._explosion = _load_or(config.EXPLOSION_SOUND_FILE, _synth_explosion)

        if self._morse:     self._morse.set_volume(0.8)
        if self._cannon:    self._cannon.set_volume(0.9)
        if self._explosion: self._explosion.set_volume(1.0)

        # Soundtrack — try a few common extensions
        for ext in ('', '.wav', '.mp3', '.ogg'):
            path = config.SOUNDTRACK_FILE if ext == '' \
                   else os.path.splitext(config.SOUNDTRACK_FILE)[0] + ext
            if os.path.isfile(path):
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(config.SOUNDTRACK_VOLUME)
                    self._soundtrack_loaded = True
                    print(f"[audio] Loaded soundtrack: {path}")
                    break
                except Exception as exc:
                    print(f"[audio] Could not load soundtrack {path}: {exc}")

        if not self._soundtrack_loaded:
            print("[audio] No soundtrack file found — background music disabled.")
            print(f"[audio]   Place a file at: {config.SOUNDTRACK_FILE}")

    # ── Soundtrack ────────────────────────────────────────────
    def start_soundtrack(self) -> None:
        """Start looping the soundtrack. Safe to call if already playing."""
        if self._soundtrack_loaded and not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(loops=-1)

    def stop_soundtrack(self) -> None:
        """Fade out and stop the soundtrack."""
        if self._soundtrack_loaded and pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(800)

    # ── Morse hold-to-beep ────────────────────────────────────
    def key_down(self) -> None:
        if self._morse:
            self._morse.stop()
            self._morse.play(loops=-1)

    def key_up(self) -> None:
        if self._morse:
            self._morse.fadeout(_FADEOUT_MS)

    # ── One-shot SFX ─────────────────────────────────────────
    def play_cannon(self) -> None:
        if self._cannon:
            self._cannon.play()

    def play_explosion(self) -> None:
        if self._explosion:
            self._explosion.play()
