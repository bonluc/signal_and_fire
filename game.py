# ─────────────────────────────────────────────────────────────
#  game.py  —  Game state, logic, wave management
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import random
import string

import pygame
import config
from entities import Ship, Cannonball
from morse import encode
from morse_input import MorseInput
from audio import AudioManager
from renderer import Renderer, BASE_X, W, H


class Game:
    MODE_MENU     = 'menu'
    MODE_MORSE    = 'morse'
    MODE_DECODE   = 'decode'
    MODE_GAMEOVER = 'gameover'

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen   = screen
        self.renderer = Renderer(screen)
        self.audio    = AudioManager()
        self._mode    = self.MODE_MENU
        self._chosen_mode: str | None = None

        self.ships:       list[Ship]       = []
        self.cannonballs: list[Cannonball] = []
        self.lives        = config.PLAYER_LIVES
        self.score        = 0
        self.wave         = 1

        self._spawn_timer     = 0.0
        self._spawn_interval  = config.SPAWN_INTERVAL_START
        self._base_speed      = config.SHIP_BASE_SPEED
        self._ships_this_wave = 0
        self._max_ships_wave  = config.WAVE_SHIPS_START

        # Intel now holds 2-digit ship NUMBERS (not tags)
        self._intel: list[str] = []

        self._morse_input    = MorseInput()
        self._feedback_msg   = ''
        self._feedback_timer = 0.0

        # Decode mode
        self._transmitted_morse = ''
        self._transmitted_tag   = ''
        self._decode_input      = ''
        self._decode_ship: Ship | None = None

    @property
    def mode(self) -> str:
        return self._mode

    # ── Main update ───────────────────────────────────────────
    def update(self, dt: float) -> None:
        self.renderer.tick(dt)
        if self._mode not in (self.MODE_MORSE, self.MODE_DECODE):
            return

        if self._feedback_timer > 0:
            self._feedback_timer -= dt

        if self._mode == self.MODE_MORSE:
            self._morse_input.tick()

        self._tick_spawning(dt)
        self._tick_ships(dt)
        self._tick_cannonballs()

        if self._mode == self.MODE_DECODE and self._decode_ship is None:
            self._find_next_decode_target()

        self._check_wave_complete()

        if self.lives <= 0:
            self.lives = 0
            self.audio.stop_soundtrack()
            self._mode = self.MODE_GAMEOVER

    # ── Draw ──────────────────────────────────────────────────
    def draw(self) -> None:
        if self._mode == self.MODE_MENU:
            self.renderer.draw_menu()
        elif self._mode in (self.MODE_MORSE, self.MODE_DECODE):
            self.renderer.draw_game(self._build_render_state())
        elif self._mode == self.MODE_GAMEOVER:
            self.renderer.draw_gameover(self.score, self.wave)

    # ── Event handling ────────────────────────────────────────
    def handle_event(self, ev: pygame.event.Event) -> None:
        if self._mode == self.MODE_MENU:
            self._handle_menu(ev)
        elif self._mode == self.MODE_MORSE:
            self._handle_morse(ev)
        elif self._mode == self.MODE_DECODE:
            self._handle_decode(ev)
        elif self._mode == self.MODE_GAMEOVER:
            self._handle_gameover(ev)

    def _handle_menu(self, ev: pygame.event.Event) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_1:
                self._start(self.MODE_MORSE)
            elif ev.key == pygame.K_2:
                self._start(self.MODE_DECODE)

    def _handle_morse(self, ev: pygame.event.Event) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_SPACE:
                self.audio.key_down()
                self._morse_input.press()
            elif ev.key == pygame.K_RETURN:
                self._submit_morse()
            elif ev.key == pygame.K_BACKSPACE:
                self._morse_input.reset()
        elif ev.type == pygame.KEYUP and ev.key == pygame.K_SPACE:
            self.audio.key_up()
            self._morse_input.release()

    def _handle_decode(self, ev: pygame.event.Event) -> None:
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key == pygame.K_RETURN:
            self._submit_decode()
        elif ev.key == pygame.K_BACKSPACE:
            self._decode_input = self._decode_input[:-1]
        elif ev.unicode and ev.unicode.upper() in (string.ascii_uppercase + string.digits):
            if len(self._decode_input) < config.SHIP_TAG_LENGTH + 2:
                self._decode_input += ev.unicode.upper()

    def _handle_gameover(self, ev: pygame.event.Event) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_r and self._chosen_mode:
                self._start(self._chosen_mode)
            elif ev.key == pygame.K_m:
                self._mode = self.MODE_MENU

    # ── Submissions ───────────────────────────────────────────
    def _submit_morse(self) -> None:
        word = self._morse_input.flush_and_get()
        if not word:
            return

        # Find the ship whose TAG matches what was morsed
        target_ship = None
        for s in self.ships:
            if s.alive and not s.exploding and s.tag == word:
                target_ship = s
                break

        if target_ship is not None and target_ship.number in self._intel:
            # Correct: player spotted the right numbered ship and morsed its tag
            self._intel.remove(target_ship.number)
            self._fire_at(word)
            self.score += config.SCORE_ENEMY_KILL
            self._set_feedback(f'✓ HIT {word}! +{config.SCORE_ENEMY_KILL}',
                               2.0, config.COL_FLASH_HIT)
        elif target_ship is not None and not target_ship.is_enemy:
            # Friendly fire
            self._fire_at(word)
            self.lives -= 1
            self.score += config.SCORE_FRIENDLY_FIRE
            self._set_feedback(f'✗ FRIENDLY FIRE {word}! -1 LIFE',
                               2.5, config.COL_FLASH_DMG)
        else:
            self._set_feedback(f'? No target found: {word}', 1.5)

    def _submit_decode(self) -> None:
        answer  = self._decode_input.strip().upper()
        correct = self._transmitted_tag
        if not answer:
            return
        if answer == correct:
            self._fire_at(correct)
            self.score += config.SCORE_DECODE_CORRECT
            self._set_feedback(
                f'✓ CORRECT! Firing on {correct}! +{config.SCORE_DECODE_CORRECT}',
                2.0, config.COL_FLASH_HIT)
        else:
            self._set_feedback(f'✗ Wrong. Correct tag was: {correct}',
                               2.0, config.COL_FLASH_DMG)
        self._clear_decode_target()

    # ── Internal helpers ──────────────────────────────────────
    def _start(self, mode: str) -> None:
        self._chosen_mode     = mode
        self._mode            = mode
        self.ships.clear()
        self.cannonballs.clear()
        self.lives             = config.PLAYER_LIVES
        self.score             = 0
        self.wave              = 1
        self._spawn_timer      = 0.0
        self._spawn_interval   = config.SPAWN_INTERVAL_START
        self._base_speed       = config.SHIP_BASE_SPEED
        self._ships_this_wave  = 0
        self._max_ships_wave   = config.WAVE_SHIPS_START
        self._intel.clear()
        self._morse_input.reset()
        self._feedback_msg   = ''
        self._feedback_timer = 0.0
        self._clear_decode_target()
        self.audio.start_soundtrack()

    def _random_tag(self) -> str:
        return ''.join(random.choices(string.ascii_uppercase, k=config.SHIP_TAG_LENGTH))

    def _random_number(self) -> str:
        """Pick a 2-digit number not already visible on screen."""
        in_use     = {s.number for s in self.ships}
        candidates = [f"{n:02d}" for n in range(10, 100)]
        available  = [n for n in candidates if n not in in_use]
        return random.choice(available) if available else f"{random.randint(10, 99):02d}"

    def _spawn_ship(self) -> None:
        tag      = self._random_tag()
        number   = self._random_number()
        is_enemy = random.random() < config.SHIP_ENEMY_CHANCE
        speed    = self._base_speed * random.uniform(
            1 - config.SHIP_SPEED_VARIANCE,
            1 + config.SHIP_SPEED_VARIANCE)
        y    = random.randint(H // 2 - 120, H // 2 + 100)
        ship = Ship(tag, number, is_enemy, speed, y)
        self.ships.append(ship)
        self._ships_this_wave += 1

        # Intel reveals the NUMBER — player must find the ship and morse its TAG
        if self._mode == self.MODE_MORSE and is_enemy:
            self._intel.append(number)
        if self._mode == self.MODE_DECODE and is_enemy and self._decode_ship is None:
            self._set_decode_target(ship)

    def _set_decode_target(self, ship: Ship) -> None:
        self._decode_ship       = ship
        self._transmitted_tag   = ship.tag
        self._transmitted_morse = encode(ship.tag)
        self._decode_input      = ''

    def _clear_decode_target(self) -> None:
        self._decode_ship       = None
        self._transmitted_morse = ''
        self._transmitted_tag   = ''
        self._decode_input      = ''

    def _fire_at(self, tag: str) -> bool:
        for ship in self.ships:
            if ship.alive and not ship.exploding and ship.tag == tag:
                cannon_y = H // 2 - 30
                cb = Cannonball(ship, BASE_X - 30, cannon_y)
                self.cannonballs.append(cb)
                ship.alive = False
                self.audio.play_cannon()
                return True
        return False

    def _set_feedback(self, msg: str, duration: float,
                      flash_color: tuple[int, int, int] | None = None) -> None:
        self._feedback_msg   = msg
        self._feedback_timer = duration
        if flash_color:
            self.renderer.trigger_flash(flash_color, 0.35)

    # ── Tick helpers ──────────────────────────────────────────
    def _tick_spawning(self, dt: float) -> None:
        self._spawn_timer += dt
        if (self._spawn_timer >= self._spawn_interval
                and self._ships_this_wave < self._max_ships_wave):
            self._spawn_timer = 0.0
            self._spawn_ship()

    def _tick_ships(self, dt: float) -> None:
        for ship in self.ships[:]:
            alive = ship.update(dt)
            if not alive:
                self.ships.remove(ship)
                continue
            if not ship.exploding and ship.x > BASE_X:
                self.ships.remove(ship)
                if ship.is_enemy:
                    self.lives -= 1
                    self._set_feedback('⚠ BREACH! Enemy reached base! -1 LIFE',
                                       2.0, config.COL_FLASH_DMG)
                    if ship.number in self._intel:
                        self._intel.remove(ship.number)
                    if self._decode_ship is ship:
                        self._clear_decode_target()
                else:
                    self.score += config.SCORE_ALLY_DELIVERY
                    self._set_feedback(
                        f'★ Supply delivered! +{config.SCORE_ALLY_DELIVERY}', 1.0)

    def _tick_cannonballs(self) -> None:
        for cb in self.cannonballs[:]:
            was_done = cb.done
            cb.update(1 / config.FPS)
            if not was_done and cb.done:
                self.audio.play_explosion()
            if cb.finished:
                self.cannonballs.remove(cb)

    def _find_next_decode_target(self) -> None:
        for ship in self.ships:
            if ship.alive and not ship.exploding and ship.is_enemy:
                self._set_decode_target(ship)
                break

    def _check_wave_complete(self) -> None:
        if (self._ships_this_wave >= self._max_ships_wave
                and not any(s for s in self.ships if not s.exploding)):

            # Restore one life if player has taken damage
            if self.lives < config.PLAYER_LIVES:
                self.lives += 1
                self._set_feedback(
                    f'★ Wave {self.wave} cleared! Hull repaired — {self.lives}/{config.PLAYER_LIVES}',
                    2.5, config.COL_FLASH_HIT)
            else:
                self._set_feedback(f'★ Wave {self.wave} cleared!', 1.5)

            self.wave            += 1
            self._base_speed      = min(self._base_speed + config.SHIP_SPEED_WAVE_INC,
                                        config.SHIP_SPEED_MAX)
            self._spawn_interval  = max(config.SPAWN_INTERVAL_MIN,
                                        self._spawn_interval - config.SPAWN_INTERVAL_DEC)
            self._max_ships_wave += config.WAVE_SHIPS_INC
            self._ships_this_wave = 0

    # ── Render state dict ─────────────────────────────────────
    def _build_render_state(self) -> dict:
        return {
            'mode':              self._mode,
            'ships':             self.ships,
            'cannonballs':       self.cannonballs,
            'score':             self.score,
            'wave':              self.wave,
            'lives':             self.lives,
            'feedback_msg':      self._feedback_msg,
            'feedback_timer':    self._feedback_timer,
            'intel':             self._intel,
            'morse_symbol':      self._morse_input.current_symbol,
            'morse_word':        self._morse_input.current_word,
            'transmitted_morse': self._transmitted_morse,
            'decode_input':      self._decode_input,
        }
