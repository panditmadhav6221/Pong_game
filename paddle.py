"""
paddle.py - Player and AI paddle entities.
Handles movement, acceleration, rendering with glow, and hit effects.
"""

import pygame
from settings import (
    PADDLE_WIDTH, PADDLE_HEIGHT, PADDLE_SPEED,
    PADDLE_ACCELERATION, PADDLE_MARGIN, NEON_CYAN, NEON_MAGENTA,
    SCREEN_HEIGHT,
)
from utils import clamp, lerp, with_alpha, glow_color


class Paddle:
    """A single paddle that can be controlled by a player or the AI."""

    def __init__(self, x: float, y: float, color: tuple = NEON_CYAN,
                 is_left: bool = True):
        self.rect = pygame.Rect(0, 0, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.rect.center = (int(x), int(y))

        self.color = color
        self.is_left = is_left

        # Physics
        self.velocity: float = 0.0
        self.target_y: float = y

        # Hit effect
        self.hit_flash: float = 0.0
        self.hit_flash_duration: float = 0.15

        # Vertical bounds
        self.min_y = PADDLE_MARGIN
        self.max_y = SCREEN_HEIGHT - PADDLE_MARGIN

    # ------------------------------------------------------------------
    # Movement helpers
    # ------------------------------------------------------------------
    def move_up(self, dt: float) -> None:
        self.velocity -= PADDLE_ACCELERATION * dt

    def move_down(self, dt: float) -> None:
        self.velocity += PADDLE_ACCELERATION * dt

    def move_towards(self, target_y: float, dt: float) -> None:
        """Move towards *target_y* using acceleration."""
        diff = target_y - self.rect.centery
        if abs(diff) > 2:
            if diff < 0:
                self.move_up(dt)
            else:
                self.move_down(dt)

    def centre(self) -> None:
        self.rect.centery = SCREEN_HEIGHT // 2
        self.velocity = 0.0

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        # Clamp velocity
        self.velocity = clamp(self.velocity, -PADDLE_SPEED, PADDLE_SPEED)

        # Apply friction when no input is being processed
        self.rect.y += self.velocity * dt

        # Bounds
        if self.rect.top < self.min_y:
            self.rect.top = self.min_y
            self.velocity = 0
        elif self.rect.bottom > self.max_y:
            self.rect.bottom = self.max_y
            self.velocity = 0

        # Flash decay
        if self.hit_flash > 0:
            self.hit_flash -= dt

    def decay_velocity(self, dt: float, factor: float = 6.0) -> None:
        """Gradually slow the paddle when no input."""
        self.velocity *= max(0, 1 - factor * dt)

    # ------------------------------------------------------------------
    # Hit effect
    # ------------------------------------------------------------------
    def trigger_hit(self) -> None:
        self.hit_flash = self.hit_flash_duration

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        r = self.rect
        col = self.color

        # Glow
        glow = glow_color(col, 1.4)
        for i in range(8, 0, -1):
            alpha = int(35 * (1 - i / 8))
            s = pygame.Surface(
                (r.width + i * 2, r.height + i * 2), pygame.SRCALPHA
            )
            pygame.draw.rect(s, with_alpha(glow, alpha),
                             s.get_rect(), border_radius=8)
            surface.blit(s, (r.x - i, r.y - i))

        # Main body
        draw_col = col
        if self.hit_flash > 0:
            t = self.hit_flash / self.hit_flash_duration
            draw_col = tuple(min(255, int(c + (255 - c) * t)) for c in col)

        pygame.draw.rect(surface, draw_col, r, border_radius=6)

        # Bright edge highlight
        edge_col = with_alpha(glow_color(draw_col, 1.6), 180)
        pygame.draw.rect(surface, edge_col, r, width=2, border_radius=6)
