# Naval Morse Game

## Project structure

```
morse_game/
├── main.py          # Entry point — run this
├── config.py        # All tunable parameters (speeds, timings, colours, …)
├── game.py          # Game state machine & logic
├── entities.py      # Ship and Cannonball classes
├── renderer.py      # All pygame drawing code
├── morse.py         # Morse code table, encode/decode helpers
├── morse_input.py   # Spacebar-timing → dot/dash → letter decoder
├── audio.py         # Sound playback (loads WAV or synthesises fallback)
└── assets/
    └── morse_beep.wav   ← place your sound file here
```

## Running

```bash
pip install pygame
python main.py
```

## Adding your sound file

Drop your `.wav` file into the `assets/` folder and name it `morse_beep.wav`
(or update `MORSE_SOUND_FILE` in `config.py` to match your filename).
The same sound is used for both dots and dashes; the game plays it on every
SPACE key-release.

## Tuning

All gameplay parameters live in **`config.py`**:

| Parameter | What it controls |
|---|---|
| `SHIP_BASE_SPEED` | Starting ship speed in px/s |
| `MORSE_DOT_MAX` | Key-hold threshold (≤ this → dot, > this → dash) |
| `MORSE_LETTER_GAP` | Silence after release before letter is committed |
| `MORSE_WORD_GAP` | Longer silence that also adds a space |
| `SHIP_ENEMY_CHANCE` | Fraction of ships that are enemies |
| `SPAWN_INTERVAL_START` | Seconds between spawns on wave 1 |
| `PLAYER_LIVES` | Starting hull integrity |
