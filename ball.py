"""
ball.py - Ball entity with physics, trail, and visual effects.
"""

import math
import random
from collections import deque

import pygame
from settings import (
    BALL_RADIUS, BALL_BASE_SPEED, BALL_SPEED_INCREMENT, BALL_MAX_SPEED,
    SCREEN_WIDTH, SCREEN_HEIGHT, NEON_WHITE, NEON_YELLOW,
)
from utils import clamp, draw_glow_circle, with_alpha


class Ball:
    """The game ball — position, velocity, trail, and rendering."""

    def __init__(self):
        self.x: float = 0.0
        self.y: float = 0.0
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.speed: float = BALL_BASE_SPEED
        self.radius: int = BALL_RADIUS
        self.color = NEON_WHITE
        self.active: bool = False

        # Trail
        self.trail_max = 14
        self.trail: deque[tuple[float, float]] = deque(maxlen=self.trail_max)

        # For smooth reset animation
        self._centre()

    # ------------------------------------------------------------------
    # Reset / serve
    # ------------------------------------------------------------------
    def _centre(self) -> None:
        self.x = SCREEN_WIDTH / 2
        self.y = SCREEN_HEIGHT / 2
        self.vx = 0.0
        self.vy = 0.0
        self.trail.clear()

    def reset(self, direction: int = 0) -> None:
        """Reset to centre and launch in *direction* (-1 left, 1 right, 0 random)."""
        self._centre()
        self.speed = BALL_BASE_SPEED
        if direction == 0:
            direction = random.choice([-1, 1])
        angle = random.uniform(-0.6, 0.6)
        self.vx = math.cos(angle) * self.speed * direction
        self.vy = math.sin(angle) * self.speed
        self.active = True

    def stop(self) -> None:
        self.active = False
        self._centre()

    # ------------------------------------------------------------------
    # Physics
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        if not self.active:
            return

        self.x += self.vx * dt
        self.y += self.vy * dt

        # Wall bounce (top / bottom)
        if self.y - self.radius <= 0:
            self.y = self.radius
            self.vy = abs(self.vy)
            return "wall"
        if self.y + self.radius >= SCREEN_HEIGHT:
            self.y = SCREEN_HEIGHT - self.radius
            self.vy = -abs(self.vy)
            return "wall"

        # Store trail
        self.trail.append((self.x, self.y))

        return None

    def check_paddle_collision(self, paddle_rect: pygame.Rect,
                               is_left_paddle: bool) -> bool:
        """Handle collision with a paddle.  Returns True on hit."""
        if not self.active:
            return False

        # Simple AABB vs circle
        closest_x = clamp(self.x, paddle_rect.left, paddle_rect.right)
        closest_y = clamp(self.y, paddle_rect.top, paddle_rect.bottom)
        dx = self.x - closest_x
        dy = self.y - closest_y
        dist_sq = dx * dx + dy * dy

        if dist_sq <= self.radius * self.radius:
            # Speed up
            self.speed = min(self.speed + BALL_SPEED_INCREMENT, BALL_MAX_SPEED)

            # Compute bounce angle based on where the ball hit the paddle
            hit_pos = (self.y - paddle_rect.centery) / (paddle_rect.height / 2)
            hit_pos = clamp(hit_pos, -1.0, 1.0)
            angle = hit_pos * (math.pi / 3)  # max 60° deflection

            direction = 1 if is_left_paddle else -1
            self.vx = math.cos(angle) * self.speed * direction
            self.vy = math.sin(angle) * self.speed

            # Push ball outside paddle to prevent sticking
            if is_left_paddle:
                self.x = paddle_rect.right + self.radius + 1
            else:
                self.x = paddle_rect.left - self.radius - 1

            return True

        return False

    def off_screen(self) -> int:
        """Return -1 if ball went off the left edge, 1 if right, 0 otherwise."""
        if self.x + self.radius < -40:
            return -1
        if self.x - self.radius > SCREEN_WIDTH + 40:
            return 1
        return 0

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        # Trail
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(180 * (i + 1) / len(self.trail)) if self.trail else 0
            sz = max(1, int(self.radius * 0.6 * (i + 1) / len(self.trail)))
            s = pygame.Surface((sz * 2, sz * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, with_alpha(self.color, alpha), (sz, sz), sz)
            surface.blit(s, (int(tx) - sz, int(ty) - sz))

        # Ball body with glow
        draw_glow_circle(surface, self.color,
                         (int(self.x), int(self.y)),
                         self.radius, glow_radius=10)
