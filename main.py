# ─────────────────────────────────────────────────────────────
#  main.py  —  Entry point: initialise pygame and run the game
# ─────────────────────────────────────────────────────────────

import sys
import pygame
import config
from game import Game


def main() -> None:
    pygame.init()
    pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)

    screen = pygame.display.set_mode((config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
    pygame.display.set_caption(config.TITLE)

    clock = pygame.time.Clock()
    game  = Game(screen)

    while True:
        dt = clock.tick(config.FPS) / 1000.0
        dt = min(dt, 0.05)     # clamp to avoid spiral-of-death on lag spikes

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            game.handle_event(ev)

        game.update(dt)
        game.draw()
        pygame.display.flip()


if __name__ == '__main__':
    main()
