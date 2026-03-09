# ─────────────────────────────────────────────────────────────
#  entities.py  —  Ship and Cannonball game objects
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import math
import random

import pygame
import config


class Ship:
    def __init__(self, tag: str, number: str, is_enemy: bool,
                 speed: float, y: int) -> None:
        self.tag      = tag       # 5-letter code  e.g. "KXQVB"
        self.number   = number    # 2-digit id     e.g. "46"
        self.is_enemy = is_enemy
        self.speed    = speed
        self.y        = y
        self.x: float = -200.0
        self.alive    = True

        self.exploding     = False
        self.explode_timer = 0.0
        self.explode_particles: list[list[float]] = []

        self.smoke_particles: list[list[float]] = []
        self._smoke_timer = 0.0

        # Randomised grey — same base, slight per-ship variation
        v = config.COL_SHIP_HULL_VAR
        b = config.COL_SHIP_HULL_BASE
        self._hull_color = (
            max(0, min(255, b[0] + random.randint(-v, v))),
            max(0, min(255, b[1] + random.randint(-v, v))),
            max(0, min(255, b[2] + random.randint(-v, v))),
        )

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x) - 60, int(self.y) - 18, 120, 36)

    def update(self, dt: float) -> bool:
        if self.exploding:
            return self._update_explosion(dt)
        self._update_sailing(dt)
        return True

    def _update_sailing(self, dt: float) -> None:
        self.x += self.speed * dt
        self._smoke_timer += dt
        if self._smoke_timer >= config.SMOKE_INTERVAL:
            self._smoke_timer = 0.0
            self.smoke_particles.append([
                self.x + 10, self.y - 18,
                random.uniform(-10, 10),
                random.uniform(-40, -20),
                1.0,
            ])
        for p in self.smoke_particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt * 0.8
        self.smoke_particles = [p for p in self.smoke_particles if p[4] > 0]

    def _update_explosion(self, dt: float) -> bool:
        self.explode_timer += dt
        for p in self.explode_particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 200 * dt
            p[4] -= dt * 2.0
        self.explode_particles = [p for p in self.explode_particles if p[4] > 0]
        return self.explode_timer < 1.5

    def trigger_explosion(self) -> None:
        self.exploding = True
        for _ in range(40):
            angle = random.uniform(0, math.pi * 2)
            spd   = random.uniform(50, 250)
            self.explode_particles.append([
                self.x, self.y,
                math.cos(angle) * spd,
                math.sin(angle) * spd,
                random.uniform(0.5, 1.2),
            ])

    def draw(self, surf: pygame.Surface) -> None:
        if self.exploding:
            self._draw_explosion(surf)
            return
        self._draw_smoke(surf)
        self._draw_hull(surf)
        

    def _draw_explosion(self, surf: pygame.Surface) -> None:
        for p in self.explode_particles:
            r = max(1, int(p[4] * 5))
            color = (
                min(255, 200 + random.randint(-30, 30)),
                min(255, int(p[4] * 100)),
                30,
            )
            pygame.draw.circle(surf, color, (int(p[0]), int(p[1])), r)

    def _draw_smoke(self, surf: pygame.Surface) -> None:
        for p in self.smoke_particles:
            s = max(2, int((1.0 - p[4]) * 12 + 3))
            pygame.draw.circle(surf, config.COL_SMOKE, (int(p[0]), int(p[1])), s)

    def _draw_hull(self, surf: pygame.Surface) -> None:
        x, y = int(self.x), int(self.y)
        col  = self._hull_color
        dark = (max(0, col[0] - 35), max(0, col[1] - 35), max(0, col[2] - 35))

        hull_pts = [
            (x - 60, y + 18), (x + 70, y + 18), (x + 80, y + 8),
            (x + 70, y - 5),  (x - 55, y - 5),  (x - 65, y + 8),
        ]
        pygame.draw.polygon(surf, col, hull_pts)
        pygame.draw.polygon(surf, (100, 105, 110), hull_pts, 1)

        # Deck stripe
        pygame.draw.rect(surf, dark, (x - 50, y - 16, 100, 11))
        # Funnel
        pygame.draw.rect(surf, (60, 60, 60), (x + 5, y - 30, 12, 18))
        pygame.draw.rect(surf, (80, 80, 80), (x + 5, y - 30, 12,  4))

        # TAG — left side of hull, smaller, dark text
        font_tag = pygame.font.SysFont('Courier New', 11, bold=True)
        tag_surf = font_tag.render(self.tag, True, (30, 30, 30))
        surf.blit(tag_surf, (x - 58, y + 3))   
        font_num = pygame.font.SysFont('Courier New', 13, bold=True)
        num_surf = font_num.render(self.number, True, (15, 15, 15))
        surf.blit(num_surf, (x + 30, y + 2))


class Cannonball:
    def __init__(self, target: Ship, origin_x: int, origin_y: int) -> None:
        self.x: float = float(origin_x)
        self.y: float = float(origin_y)
        self.target   = target
        self.done     = False
        self._trail: list[tuple[int, int]] = []

    def update(self, dt: float) -> None:
        if self.done:
            return
        tx, ty = self.target.x, self.target.y
        dx, dy = tx - self.x,   ty - self.y
        dist   = math.hypot(dx, dy)
        step   = config.CANNONBALL_SPEED * dt
        if dist <= step:
            self.x, self.y = tx, ty
            self.target.trigger_explosion()
            self.done = True
        else:
            self.x += dx / dist * step
            self.y += dy / dist * step
        self._trail.append((int(self.x), int(self.y)))
        if len(self._trail) > config.CANNONBALL_TRAIL_LEN:
            self._trail.pop(0)

    def draw(self, surf: pygame.Surface) -> None:
        for i, pos in enumerate(self._trail):
            alpha = i / max(1, len(self._trail))
            r     = max(1, int(alpha * 4))
            pygame.draw.circle(surf, (255, 200, 80), pos, r)
        if not self.done:
            pygame.draw.circle(surf, (255, 240, 100), (int(self.x), int(self.y)), 5)

    @property
    def finished(self) -> bool:
        return self.done and self.target.explode_timer > 1.5
