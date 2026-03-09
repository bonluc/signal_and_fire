# ─────────────────────────────────────────────────────────────
#  morse_input.py  —  Spacebar → dot/dash → letter decoder
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import time
import config
from morse import REVERSE_TABLE


class MorseInput:
    """Converts raw key press/release timings into decoded text.

    Timing constants are read from config so they're tweakable
    without touching this file.

    Usage:
        mi = MorseInput()
        # on KEYDOWN SPACE  → mi.press()
        # on KEYUP   SPACE  → is_dot = mi.release()   # returns True/False
        # each frame        → mi.tick()               # auto-commits letters
        # read result       → mi.current_word          # e.g. "AB"
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.current_symbol: str  = ''   # dots/dashes accumulating for one letter
        self.current_word:   str  = ''   # decoded letters so far
        self._press_time:    float | None = None
        self._last_release:  float | None = None

    # ── Key events ────────────────────────────────────────────
    def press(self) -> None:
        """Call when SPACE key is pressed down."""
        now = time.time()
        self._press_time = now

        # Use the gap since last release to detect letter/word boundaries
        if self._last_release is not None:
            gap = now - self._last_release
            if gap >= config.MORSE_WORD_GAP:
                self._commit_letter()
                self.current_word += ' '
            elif gap >= config.MORSE_LETTER_GAP:
                self._commit_letter()

    def release(self) -> bool:
        """Call when SPACE key is released.

        Returns:
            True  → dot was registered
            False → dash was registered
        """
        if self._press_time is None:
            return True
        duration = time.time() - self._press_time
        self._press_time   = None
        self._last_release = time.time()

        is_dot = duration <= config.MORSE_DOT_MAX
        self.current_symbol += '.' if is_dot else '-'
        return is_dot

    # ── Per-frame tick ────────────────────────────────────────
    def tick(self) -> None:
        """Call once per frame to auto-commit a letter on silence."""
        if self._press_time is not None:
            return   # key is currently held
        if self._last_release is None:
            return
        if self.current_symbol and (time.time() - self._last_release) >= config.MORSE_LETTER_GAP:
            self._commit_letter()

    # ── Internal ──────────────────────────────────────────────
    def _commit_letter(self) -> None:
        if self.current_symbol:
            letter = REVERSE_TABLE.get(self.current_symbol, '?')
            self.current_word += letter
            self.current_symbol = ''

    # ── Convenience ───────────────────────────────────────────
    @property
    def committed_word(self) -> str:
        """Decoded letters committed so far (does NOT flush current symbol)."""
        return self.current_word.strip()

    def flush_and_get(self) -> str:
        """Commit any pending symbol and return the full word, then reset."""
        self._commit_letter()
        word = self.current_word.strip()
        self.reset()
        return word
