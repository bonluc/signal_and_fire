# ─────────────────────────────────────────────────────────────
#  renderer.py  —  All pygame drawing logic
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import math
import pygame

import config
from morse import MORSE_TABLE


W = config.WINDOW_WIDTH
H = config.WINDOW_HEIGHT
BASE_X = W - 80


class Renderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font_title = pygame.font.SysFont('Courier New', 42, bold=True)
        self.font_big   = pygame.font.SysFont('Courier New', 28, bold=True)
        self.font_med   = pygame.font.SysFont('Courier New', 18)
        self.font_small = pygame.font.SysFont('Courier New', 14)
        self.font_mono  = pygame.font.SysFont('Courier New', 16, bold=True)

        self.water_offset: float = 0.0
        self.flash_timer:  float = 0.0
        self.flash_color         = config.COL_FLASH_HIT

    # ── Public entry points ───────────────────────────────────
    def draw_menu(self) -> None:
        self.screen.fill(config.COL_BG)
        self._draw_water_bg()
        self._draw_menu_content()

    def draw_game(self, game_state: dict) -> None:
        self.screen.fill(config.COL_BG)
        self._draw_water_bg()
        self._draw_flash()
        self._draw_base()
        for ship in game_state['ships']:
            ship.draw(self.screen)
        for cb in game_state['cannonballs']:
            cb.draw(self.screen)
        self._draw_hud(game_state)
        if game_state['mode'] == 'morse':
            self._draw_morse_panel(game_state)
        elif game_state['mode'] == 'decode':
            self._draw_decode_panel(game_state)

    def draw_gameover(self, score: int, wave: int) -> None:
        self.screen.fill(config.COL_BG)
        self._draw_water_bg()
        self._draw_gameover_box(score, wave)

    # ── Per-frame update ──────────────────────────────────────
    def tick(self, dt: float) -> None:
        self.water_offset = (self.water_offset + config.WATER_SCROLL_SPEED * dt) % 60
        if self.flash_timer > 0:
            self.flash_timer -= dt

    def trigger_flash(self, color: tuple[int, int, int], duration: float = 0.35) -> None:
        self.flash_color = color
        self.flash_timer = duration

    # ── Water background ──────────────────────────────────────
    def _draw_water_bg(self) -> None:
        pygame.draw.rect(self.screen, config.COL_WATER,
                         (0, H // 2 - 150, W, H))
        for row in range(config.WATER_WAVE_ROWS):
            y    = H // 2 - 120 + row * config.WATER_WAVE_GAP
            even = row % 2 == 0
            for xi in range(-1, W // 60 + 2):
                wx  = xi * 60 + (self.water_offset if even else -self.water_offset)
                pts = [
                    (wx,      y),
                    (wx + 15, y - 6),
                    (wx + 30, y),
                    (wx + 45, y - 6),
                    (wx + 60, y),
                ]
                pygame.draw.lines(self.screen, config.COL_SEA_LINE, False, pts, 1)

    # ── Screen flash ──────────────────────────────────────────
    def _draw_flash(self) -> None:
        if self.flash_timer <= 0:
            return
        alpha   = min(1.0, self.flash_timer * 4) * 80
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((*self.flash_color, int(alpha)))
        self.screen.blit(overlay, (0, 0))

    # ── Base ──────────────────────────────────────────────────
    def _draw_base(self) -> None:
        bx = BASE_X
        by = H // 2
        pts = [
            (bx,      by + 130), (W,        by + 130),
            (W,        by - 160), (bx + 30,  by - 160),
            (bx,       by -  80),
        ]
        pygame.draw.polygon(self.screen, config.COL_BASE,      pts)
        pygame.draw.polygon(self.screen, config.COL_BASE_WALL, pts, 2)

        # Cannon
        cy = by - 30
        pygame.draw.rect(self.screen, (80, 80, 80), (bx - 20, cy - 8, 40, 16), border_radius=4)
        pygame.draw.rect(self.screen, (60, 60, 60), (bx - 30, cy - 5, 18, 10), border_radius=3)
        lbl = self.font_small.render('BASE', True, config.COL_GOLD)
        self.screen.blit(lbl, (bx + 10, cy - 30))

    # ── HUD ───────────────────────────────────────────────────
    def _draw_hud(self, gs: dict) -> None:
        pygame.draw.rect(self.screen, config.COL_PANEL, (0, 0, W, 48))
        pygame.draw.line(self.screen, config.COL_GOLD, (0, 48), (W, 48), 1)

        score_t = self.font_big.render(f'SCORE: {gs["score"]:05d}', True, config.COL_GOLD)
        self.screen.blit(score_t, (20, 10))

        wave_t = self.font_big.render(f'WAVE {gs["wave"]}', True, config.COL_TEXT)
        self.screen.blit(wave_t, (W // 2 - wave_t.get_width() // 2, 10))

        for i in range(config.PLAYER_LIVES):
            color = config.COL_GREEN if i < gs['lives'] else config.COL_RED
            pygame.draw.circle(self.screen, color, (W - 180 + i * 32, 24), 10)
            pygame.draw.circle(self.screen, (255, 255, 255), (W - 180 + i * 32, 24), 10, 1)
        hull_lbl = self.font_small.render('HULL', True, config.COL_DIM)
        self.screen.blit(hull_lbl, (W - 190, 36))

        msg  = gs.get('feedback_msg', '')
        tmr  = gs.get('feedback_timer', 0.0)
        if tmr > 0 and msg:
            good = any(c in msg for c in ('✓', '★'))
            col  = config.COL_GREEN if good else (
                   config.COL_WARNING if '⚠' in msg else config.COL_RED)
            fb = self.font_med.render(msg, True, col)
            self.screen.blit(fb, (W // 2 - fb.get_width() // 2, 58))

    # ── Morse panel ───────────────────────────────────────────
    def _draw_morse_panel(self, gs: dict) -> None:
        panel_y = H - 165
        pygame.draw.rect(self.screen, config.COL_PANEL, (0, panel_y, W, 165))
        pygame.draw.line(self.screen, config.COL_GOLD, (0, panel_y), (W, panel_y), 1)

        # Intel list — shows 2-digit NUMBERS; player finds ship and morses its tag
        intel_title = self.font_med.render('INTEL — Destroy ships numbered:', True, config.COL_RED)
        self.screen.blit(intel_title, (20, panel_y + 10))
        for i, number in enumerate(gs['intel'][:8]):
            col_x = 20  + (i // 2) * 90
            row_y = panel_y + 36 + (i %  2) * 26
            t = self.font_big.render(number, True, config.COL_WARNING)
            self.screen.blit(t, (col_x, row_y))

        # Divider
        pygame.draw.line(self.screen, config.COL_PANEL2,
                         (0, panel_y + 88), (W, panel_y + 88), 1)

        # Current morse symbol (visual dots/dashes)
        sym    = gs['morse_symbol']
        word   = gs['morse_word']

        sym_lbl = self.font_small.render('CURRENT SYMBOL:', True, config.COL_DIM)
        self.screen.blit(sym_lbl, (20, panel_y + 98))
        for i, ch in enumerate(sym):
            if ch == '.':
                pygame.draw.circle(self.screen, config.COL_MORSE_DOT,
                                   (185 + i * 24, panel_y + 108), 7)
            else:
                pygame.draw.rect(self.screen, config.COL_MORSE_DOT,
                                 (173 + i * 24, panel_y + 104, 20, 8))

        # Word being built
        word_lbl = self.font_small.render('INPUT:', True, config.COL_DIM)
        self.screen.blit(word_lbl, (420, panel_y + 98))
        word_surf = self.font_big.render(word if word else '—', True, config.COL_GOLD)
        self.screen.blit(word_surf, (490, panel_y + 93))

        # Controls
        hints = [
            'SPACE: tap = dot  |  hold = dash',
            'Pause between letters auto-commits',
            'ENTER to fire  |  BACKSPACE to clear',
        ]
        for i, h in enumerate(hints):
            ht = self.font_small.render(h, True, config.COL_DIM)
            self.screen.blit(ht, (W - 370, panel_y + 94 + i * 20))

    # ── Decode panel ──────────────────────────────────────────
    def _draw_decode_panel(self, gs: dict) -> None:
        panel_y = H - 195
        pygame.draw.rect(self.screen, config.COL_PANEL, (0, panel_y, W, 195))
        pygame.draw.line(self.screen, config.COL_GOLD, (0, panel_y), (W, panel_y), 1)

        title = self.font_med.render('INCOMING TRANSMISSION:', True, config.COL_GOLD)
        self.screen.blit(title, (20, panel_y + 10))

        morse_str = gs.get('transmitted_morse', '')
        if morse_str:
            # Visual dots/dashes
            x = 20
            y = panel_y + 36
            for sym in morse_str.split(' '):
                if sym == '':
                    x += 18
                    continue
                for ch in sym:
                    if ch == '.':
                        pygame.draw.circle(self.screen, config.COL_MORSE_DOT,
                                           (x + 7, y + 7), 7)
                        x += 20
                    elif ch == '-':
                        pygame.draw.rect(self.screen, config.COL_MORSE_DOT,
                                         (x, y + 3, 22, 8))
                        x += 28
                x += 12
        else:
            no_sig = self.font_med.render(
                'No transmission — waiting for enemy ship...', True, config.COL_DIM)
            self.screen.blit(no_sig, (20, panel_y + 38))

        # Decode text input
        pygame.draw.line(self.screen, config.COL_PANEL2,
                         (0, panel_y + 98), (W, panel_y + 98), 1)
        prompt = self.font_med.render('DECODE ▶', True, config.COL_DIM)
        self.screen.blit(prompt, (20, panel_y + 108))
        inp = gs.get('decode_input', '')
        inp_surf = self.font_big.render(inp + '|', True, config.COL_GOLD)
        self.screen.blit(inp_surf, (140, panel_y + 104))

        h1 = self.font_small.render(
            'Type the 5-letter tag you decoded, then ENTER to fire.', True, config.COL_DIM)
        self.screen.blit(h1, (20, panel_y + 145))

        # Compact morse reference on the right
        ref_x = W - 400
        letters = list(MORSE_TABLE.items())[:26]
        for i, (ch, code) in enumerate(letters):
            col_i = i // 7
            row_i = i % 7
            r = self.font_small.render(f'{ch}:{code}', True, (70, 100, 130))
            self.screen.blit(r, (ref_x + col_i * 88, panel_y + 10 + row_i * 26))

    # ── Menu ──────────────────────────────────────────────────
    def _draw_menu_content(self) -> None:
        title = self.font_title.render('⚓  NAVAL MORSE  ⚓', True, config.COL_GOLD)
        self.screen.blit(title, (W // 2 - title.get_width() // 2, 75))

        sub = self.font_med.render(
            'Defend the base. Send and receive morse.', True, config.COL_DIM)
        self.screen.blit(sub, (W // 2 - sub.get_width() // 2, 135))

        cards = [
            ('1', 'MORSE MODE',
             'Intel reveals enemy ship NUMBERS.',
             'Find the ship, morse its 5-letter tag, ENTER to fire.'),
            ('2', 'DECODE MODE',
             'A morse transmission names an enemy ship.',
             'Decode it, type the tag, then ENTER to fire.'),
        ]
        for i, (key, name, d1, d2) in enumerate(cards):
            cx = 220 + i * 480
            cy = 275
            pygame.draw.rect(self.screen, config.COL_PANEL2,
                             (cx - 180, cy - 15, 360, 175), border_radius=10)
            pygame.draw.rect(self.screen, config.COL_GOLD,
                             (cx - 180, cy - 15, 360, 175), 2, border_radius=10)
            k = self.font_big.render(f'[{key}]  {name}', True, config.COL_GOLD)
            self.screen.blit(k, (cx - k.get_width() // 2, cy + 10))
            for j, line in enumerate((d1, d2)):
                s = self.font_small.render(line, True, config.COL_TEXT if j == 0 else config.COL_DIM)
                self.screen.blit(s, (cx - s.get_width() // 2, cy + 58 + j * 22))

        # Morse reference table
        ref_y = 498
        ref_t = self.font_small.render('MORSE REFERENCE (A–Z)', True, config.COL_GOLD)
        self.screen.blit(ref_t, (W // 2 - ref_t.get_width() // 2, ref_y))
        for i, (ch, code) in enumerate(list(MORSE_TABLE.items())[:26]):
            x = 120 + (i % 9) * 100
            y = ref_y + 22 + (i // 9) * 20
            s = self.font_small.render(f'{ch}: {code}', True, config.COL_DIM)
            self.screen.blit(s, (x, y))

    # ── Game over ─────────────────────────────────────────────
    def _draw_gameover_box(self, score: int, wave: int) -> None:
        bx, by, bw, bh = W // 2 - 280, H // 2 - 160, 560, 320
        pygame.draw.rect(self.screen, config.COL_PANEL, (bx, by, bw, bh), border_radius=14)
        pygame.draw.rect(self.screen, config.COL_RED,   (bx, by, bw, bh), 2, border_radius=14)

        lines = [
            (self.font_title, 'GAME OVER',           config.COL_RED,   -125),
            (self.font_big,   f'Final Score: {score}', config.COL_GOLD, -55),
            (self.font_med,   f'Survived to Wave {wave}', config.COL_TEXT, -5),
            (self.font_med,   '[R] Retry',            config.COL_GREEN,  65),
            (self.font_med,   '[M] Main Menu',        config.COL_DIM,   105),
        ]
        for font, text, color, dy in lines:
            s = font.render(text, True, color)
            self.screen.blit(s, (W // 2 - s.get_width() // 2, H // 2 + dy))
