"""
ai.py - Computer-controlled paddle opponent.
Supports three difficulty tiers with natural-looking behaviour.
"""

import random
import pygame

from settings import AI_DIFFICULTIES, SCREEN_HEIGHT, PADDLE_MARGIN
from utils import clamp


class AIController:
    """Controls a paddle to chase the ball with configurable imperfection."""

    def __init__(self, difficulty: str = "medium"):
        self.set_difficulty(difficulty)
        # Internal state
        self._target_y: float = SCREEN_HEIGHT / 2
        self._reaction_timer: float = 0.0
        self._error_offset: float = 0.0
        self._error_timer: float = 0.0
        self._panic: float = 0.0  # extra speed when ball is very close

    def set_difficulty(self, difficulty: str) -> None:
        self.difficulty = difficulty
        cfg = AI_DIFFICULTIES.get(difficulty, AI_DIFFICULTIES["medium"])
        self.reaction_delay: float = cfg["reaction_delay"]
        self.speed_factor: float = cfg["speed_factor"]
        self.error_margin: float = cfg["error_margin"]
        self.predictiveness: float = cfg["predictiveness"]

    # ------------------------------------------------------------------
    # Core update
    # ------------------------------------------------------------------
    def update(self, dt: float, paddle: pygame.Rect,
               ball_x: float, ball_y: float,
               ball_vx: float, ball_vy: float) -> float:
        """
        Return a movement delta for the paddle to apply.
        Call paddle.move_towards(target, dt) or use the returned value.
        """
        # React to new ball position only after a delay
        self._reaction_timer -= dt
        if self._reaction_timer <= 0:
            self._reaction_timer = self.reaction_delay
            self._target_y = self._compute_target(
                paddle, ball_x, ball_y, ball_vx, ball_vy
            )
            # Jitter
            self._error_offset = random.uniform(
                -self.error_margin, self.error_margin
            )

        # Refresh error offset periodically
        self._error_timer -= dt
        if self._error_timer <= 0:
            self._error_timer = random.uniform(0.3, 0.8)
            self._error_offset = random.uniform(
                -self.error_margin, self.error_margin
            )

        target = self._target_y + self._error_offset
        target = clamp(target, PADDLE_MARGIN,
                       SCREEN_HEIGHT - PADDLE_MARGIN)

        # Panic mode: speed boost when ball is very close
        dist = abs(ball_x - paddle.centerx)
        if dist < 180:
            self._panic = clamp(1.0 - dist / 180, 0, 1)
        else:
            self._panic = 0.0

        # Move towards the target
        diff = target - paddle.centery
        max_speed = (
            paddle.height * (self.speed_factor + self._panic * 0.35) * 4
        )

        if abs(diff) < 4:
            return 0.0

        return clamp(diff, -max_speed * dt, max_speed * dt)

    # ------------------------------------------------------------------
    # Target prediction
    # ------------------------------------------------------------------
    def _compute_target(self, paddle: pygame.Rect,
                        ball_x: float, ball_y: float,
                        ball_vx: float, ball_vy: float) -> float:
        """Predict where the ball will cross the paddle's x-coordinate."""
        # If ball is moving away, drift towards centre
        if (paddle.centerx < SCREEN_HEIGHT / 2 and ball_vx < 0) or \
           (paddle.centerx > SCREEN_HEIGHT / 2 and ball_vx > 0):
            return SCREEN_HEIGHT / 2 + random.uniform(
                -self.error_margin, self.error_margin
            )

        # Simulate ball forward to paddle
        if abs(ball_vx) < 1:
            return ball_y

        time_to_reach = abs(paddle.centerx - ball_x) / abs(ball_vx)

        # Predict with diminishing accuracy
        predicted_y = ball_y + ball_vy * time_to_reach * self.predictiveness

        # Bounce prediction (very simplified)
        bounces = 0
        while (predicted_y < 0 or predicted_y > SCREEN_HEIGHT) and bounces < 4:
            if predicted_y < 0:
                predicted_y = -predicted_y
            elif predicted_y > SCREEN_HEIGHT:
                predicted_y = 2 * SCREEN_HEIGHT - predicted_y
            bounces += 1

        predicted_y = clamp(predicted_y, PADDLE_MARGIN,
                            SCREEN_HEIGHT - PADDLE_MARGIN)
        return predicted_y
