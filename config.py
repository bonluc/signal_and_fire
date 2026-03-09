# ─────────────────────────────────────────────────────────────
#  config.py  —  All tunable game parameters in one place
# ─────────────────────────────────────────────────────────────

# ── Window ────────────────────────────────────────────────────
WINDOW_WIDTH  = 1100
WINDOW_HEIGHT = 650
FPS           = 60
TITLE         = "NAVAL MORSE — Defend the Base"

# ── Ships ─────────────────────────────────────────────────────
SHIP_BASE_SPEED      = 27.5   # pixels/sec
SHIP_SPEED_VARIANCE  = 0.15   # ± fraction around base speed
SHIP_SPEED_WAVE_INC  = 4.0    # added per wave
SHIP_SPEED_MAX       = 80.0   # hard cap
SHIP_ENEMY_CHANCE    = 0.40   # probability a spawned ship is an enemy
SHIP_TAG_LENGTH      = 5      # characters in each ship tag

# ── Waves / Spawning ──────────────────────────────────────────
WAVE_SHIPS_START     = 5      # ships to clear in wave 1
WAVE_SHIPS_INC       = 2      # extra ships per wave
SPAWN_INTERVAL_START = 4.0    # seconds between spawns (wave 1)
SPAWN_INTERVAL_MIN   = 1.2    # fastest spawn rate
SPAWN_INTERVAL_DEC   = 0.3    # reduction per wave

# ── Player ────────────────────────────────────────────────────
PLAYER_LIVES         = 5

# ── Scoring ───────────────────────────────────────────────────
SCORE_ENEMY_KILL     = 100
SCORE_ALLY_DELIVERY  = 20
SCORE_FRIENDLY_FIRE  = -50
SCORE_DECODE_CORRECT = 120

# ── Morse input timing (all in seconds) ───────────────────────
MORSE_DOT_MAX        = 0.11   # key held ≤ this → dot;  > this → dash
MORSE_LETTER_GAP     = 0.2    # silence after release → commit current letter
MORSE_WORD_GAP       = 10     # longer silence → commit letter + add space

# ── Audio ─────────────────────────────────────────────────────
MORSE_SOUND_FILE     = "assets/morse_beep.wav"
CANNON_SOUND_FILE    = "assets/cannon_fire.wav"
EXPLOSION_SOUND_FILE = "assets/explosion.wav"
SOUNDTRACK_FILE      = "assets/soundtrack.wav"  # also accepts .mp3/.ogg
SOUNDTRACK_VOLUME    = 0.35                      # 0.0 – 1.0

MORSE_DOT_DURATION   = 80     # ms  (fallback synth)
MORSE_DASH_DURATION  = 240    # ms  (fallback synth)
MORSE_BEEP_FREQ      = 700    # Hz  (fallback synth)

# ── Cannonball ────────────────────────────────────────────────
CANNONBALL_SPEED     = 600    # pixels/sec
CANNONBALL_TRAIL_LEN = 12

# ── Visual ────────────────────────────────────────────────────
WATER_SCROLL_SPEED   = 20     # pixels/sec
WATER_WAVE_ROWS      = 8
WATER_WAVE_GAP       = 45
SMOKE_INTERVAL       = 0.3    # seconds between smoke puffs

# Ship hull — all ships same neutral grey; per-ship variation within ±VAR
COL_SHIP_HULL_BASE   = (175, 180, 185)
COL_SHIP_HULL_VAR    = 18

# ── Colors ────────────────────────────────────────────────────
COL_BG        = (10,  20,  35)
COL_WATER     = (15,  40,  70)
COL_SEA_LINE  = (20,  60, 100)
COL_BASE      = (80,  60,  30)
COL_BASE_WALL = (100, 80,  40)
COL_ENEMY     = (200, 60,  60)   # kept for feedback/flash only
COL_ALLY      = (60,  160, 100)  # kept for feedback/flash only
COL_TEXT      = (220, 220, 200)
COL_DIM       = (120, 120, 100)
COL_GOLD      = (220, 180,  60)
COL_RED       = (220,  80,  60)
COL_GREEN     = (80,  200, 120)
COL_PANEL     = (20,   35,  55)
COL_PANEL2    = (25,   45,  70)
COL_MORSE_DOT = (180, 220, 255)
COL_SMOKE     = (160, 160, 140)
COL_WARNING   = (220, 160,  40)
COL_FLASH_HIT = (80,  200, 120)
COL_FLASH_DMG = (220,  80,  60)
