"""
game.py - Core gameplay logic.
Manages paddles, ball, AI, scoring, countdown, effects, and rendering.
"""

import math
import time as _time

import pygame

from settings import (
    GameSettings, GameStats, SCREEN_WIDTH, SCREEN_HEIGHT,
    PADDLE_MARGIN, PADDLE_WIDTH, PADDLE_HEIGHT,
    COUNTDOWN_DURATION, WINNING_SCORE_DEFAULT,
    NEON_CYAN, NEON_MAGENTA, NEON_WHITE, NEON_DIM,
    BG_COLOR, MIDLINE_COLOR, TEXT_COLOR, SHADOW_COLOR,
    BALL_BASE_SPEED,
)
from paddle import Paddle
from ball import Ball
from ai import AIController
from sounds import SoundManager
from utils import (
    ParticleSystem, ScreenShake, AnimatedBackground,
    draw_text, draw_glow_line, load_font, with_alpha, glow_color, lerp,
)


class GameState:
    """Manages a single Pong match."""

    COUNTDOWN = "countdown"
    PLAYING = "playing"
    SCORED = "scored"
    GAME_OVER = "game_over"

    def __init__(self, settings: GameSettings, stats: GameStats,
                 sounds: SoundManager, mode: str = "single",
                 difficulty: str = "medium"):
        self.settings = settings
        self.stats = stats
        self.sounds = sounds
        self.mode = mode  # "single" or "multiplayer"
        self.difficulty = difficulty

        # Entities
        half_gap = PADDLE_MARGIN + PADDLE_WIDTH
        self.paddle1 = Paddle(
            half_gap, SCREEN_HEIGHT / 2, NEON_CYAN, is_left=True
        )
        self.paddle2 = Paddle(
            SCREEN_WIDTH - half_gap, SCREEN_HEIGHT / 2,
            NEON_MAGENTA, is_left=False,
        )
        self.ball = Ball()
        self.ai = AIController(difficulty)

        # Scores
        self.score1: int = 0
        self.score2: int = 0
        self.winning_score: int = settings.winning_score or WINNING_SCORE_DEFAULT

        # State
        self.phase = self.COUNTDOWN
        self.countdown: float = COUNTDOWN_DURATION
        self.round_direction: int = 0  # who served
        self.paused: bool = False
        self.match_start_time: float = _time.time()
        self.match_elapsed: float = 0.0
        self.game_over_result: str = ""  # "win" / "lose" / "draw"

        # Effects
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self.bg = AnimatedBackground(SCREEN_WIDTH, SCREEN_HEIGHT, 35)

        # Fonts
        self.font_big = load_font(None, 80)
        self.font_med = load_font(None, 44)
        self.font_small = load_font(None, 28)

        # Countdown beep timer
        self._last_countdown_beep: int = -1

        # Start first round
        self._start_countdown(1)

    # ------------------------------------------------------------------
    # Countdown
    # ------------------------------------------------------------------
    def _start_countdown(self, direction: int) -> None:
        self.phase = self.COUNTDOWN
        self.countdown = COUNTDOWN_DURATION
        self.round_direction = direction
        self.ball.stop()
        self._last_countdown_beep = -1

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def handle_input(self, dt: float) -> str | None:
        """Process keyboard input.  Returns action strings or None."""
        keys = pygame.key.get_pressed()

        if self.phase != self.PLAYING:
            return None

        # Player 1 (W / S)
        if keys[pygame.K_w]:
            self.paddle1.move_up(dt)
        elif keys[pygame.K_s]:
            self.paddle1.move_down(dt)
        else:
            self.paddle1.decay_velocity(dt)

        # Player 2 (arrows) — only in multiplayer
        if self.mode == "multiplayer":
            if keys[pygame.K_UP]:
                self.paddle2.move_up(dt)
            elif keys[pygame.K_DOWN]:
                self.paddle2.move_down(dt)
            else:
                self.paddle2.decay_velocity(dt)

        return None

    # ------------------------------------------------------------------
    # AI update
    # ------------------------------------------------------------------
    def _update_ai(self, dt: float) -> None:
        if self.mode != "single":
            return
        dy = self.ai.update(
            dt, self.paddle2.rect,
            self.ball.x, self.ball.y,
            self.ball.vx, self.ball.vy,
        )
        self.paddle2.rect.y += dy
        # Keep in bounds
        self.paddle2.rect.y = max(
            self.paddle2.min_y,
            min(self.paddle2.max_y - self.paddle2.rect.height,
                self.paddle2.rect.y)
        )

    # ------------------------------------------------------------------
    # Main update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> dict | None:
        """Advance the game by *dt* seconds. Returns events."""
        self.bg.update(dt)
        self.shake.update(dt)
        self.particles.update(dt)

        if self.paused:
            return None

        # --- Countdown ---
        if self.phase == self.COUNTDOWN:
            self.countdown -= dt
            beep = int(self.countdown) + 1
            if beep != self._last_countdown_beep and beep > 0:
                self._last_countdown_beep = beep
                self.sounds.play("click")
            if self.countdown <= 0:
                self.phase = self.PLAYING
                self.ball.reset(self.round_direction)
            return None

        # --- Game Over ---
        if self.phase == self.GAME_OVER:
            return None

        # --- Playing ---
        # Move paddles
        self.paddle1.update(dt)
        self._update_ai(dt)

        # Ball physics
        result = self.ball.update(dt)
        if result == "wall":
            self.sounds.play("wall_bounce")

        # Paddle collisions
        if self.ball.check_paddle_collision(self.paddle1.rect, True):
            self.paddle1.trigger_hit()
            self.sounds.play("paddle_hit")
            self.particles.emit(
                self.ball.x, self.ball.y, NEON_CYAN,
                count=12, speed=160, life=0.35,
            )

        if self.ball.check_paddle_collision(self.paddle2.rect, False):
            self.paddle2.trigger_hit()
            self.sounds.play("paddle_hit")
            self.particles.emit(
                self.ball.x, self.ball.y, NEON_MAGENTA,
                count=12, speed=160, life=0.35,
            )

        # Score check
        scorer = self.ball.off_screen()
        if scorer != 0:
            return self._on_score(scorer)

        return None

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------
    def _on_score(self, scorer: int) -> dict:
        """Handle a point scored.  Returns an event dict."""
        if scorer == -1:
            # Ball went off left → player 2 scores
            self.score2 += 1
            self.sounds.play("score")
            self._score_effects(
                self.ball.x, self.ball.y, NEON_MAGENTA
            )
            self.round_direction = -1  # serve towards scorer
        else:
            # Ball went off right → player 1 scores
            self.score1 += 1
            self.sounds.play("score")
            self._score_effects(
                self.ball.x, self.ball.y, NEON_CYAN
            )
            self.round_direction = 1

        # Check win
        if self.score1 >= self.winning_score or self.score2 >= self.winning_score:
            return self._on_game_over()

        # Next round
        self._start_countdown(self.round_direction)
        return {"event": "scored"}

    def _score_effects(self, x: float, y: float, color: tuple) -> None:
        self.particles.emit(x, y, color, count=30, speed=280, life=0.7)
        self.shake.trigger(8)

    def _on_game_over(self) -> dict:
        self.phase = self.GAME_OVER
        self.match_elapsed = _time.time() - self.match_start_time
        won = self.score1 > self.score2
        self.game_over_result = "win" if won else "lose"
        self.sounds.play("victory")
        self.stats.record_match(won, max(self.score1, self.score2),
                                self.match_elapsed)
        return {"event": "game_over", "won": won}

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(BG_COLOR)
        self.bg.draw(surface)

        # Apply screen shake offset
        shake_surf = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )

        self._draw_midline(shake_surf)
        self._draw_scores(shake_surf)
        self._draw_fps(shake_surf)
        self._draw_timer(shake_surf)
        self.paddle1.draw(shake_surf)
        self.paddle2.draw(shake_surf)
        self.ball.draw(shake_surf)
        self.particles.draw(shake_surf)

        if self.phase == self.COUNTDOWN:
            self._draw_countdown(shake_surf)

        if self.paused:
            self._draw_pause_overlay(shake_surf)

        self.shake.apply(shake_surf, surface)

    def _draw_midline(self, surface: pygame.Surface) -> None:
        draw_glow_line(
            surface, MIDLINE_COLOR,
            (SCREEN_WIDTH // 2, 0),
            (SCREEN_WIDTH // 2, SCREEN_HEIGHT),
            width=2, glow_radius=4,
        )

    def _draw_scores(self, surface: pygame.Surface) -> None:
        # Player 1 score (left)
        draw_text(surface, str(self.score1), self.font_big,
                  NEON_CYAN, (SCREEN_WIDTH // 4, 60), shadow=True)
        # Player 2 score (right)
        draw_text(surface, str(self.score2), self.font_big,
                  NEON_MAGENTA,
                  (3 * SCREEN_WIDTH // 4, 60), shadow=True)

        # Player labels
        p1_label = "P1" if self.mode == "multiplayer" else "YOU"
        p2_label = "P2" if self.mode == "multiplayer" else "CPU"
        draw_text(surface, p1_label, self.font_small,
                  with_alpha(NEON_CYAN, 160),
                  (SCREEN_WIDTH // 4, 110), shadow=False)
        draw_text(surface, p2_label, self.font_small,
                  with_alpha(NEON_MAGENTA, 160),
                  (3 * SCREEN_WIDTH // 4, 110), shadow=False)

    def _draw_fps(self, surface: pygame.Surface) -> None:
        fps = pygame.time.get_ticks()
        # Approximate FPS from last frame (set externally)
        fps_text = f"FPS: {int(self._current_fps) if hasattr(self, '_current_fps') else '—'}"
        draw_text(surface, fps_text, load_font(None, 20),
                  TEXT_COLOR, (70, 20), shadow=False)

    def _draw_timer(self, surface: pygame.Surface) -> None:
        elapsed = _time.time() - self.match_start_time
        mins = int(elapsed) // 60
        secs = int(elapsed) % 60
        draw_text(surface, f"{mins:02d}:{secs:02d}",
                  load_font(None, 22),
                  TEXT_COLOR,
                  (SCREEN_WIDTH // 2, 22), shadow=False)

    def _draw_countdown(self, surface: pygame.Surface) -> None:
        # Dim
        ov = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        ov.fill((0, 0, 0, 120))
        surface.blit(ov, (0, 0))

        num = max(1, int(self.countdown) + 1)
        pulse = 0.8 + 0.2 * math.sin(self.countdown * 8)
        col = tuple(int(c * pulse) for c in NEON_WHITE)
        draw_text(surface, str(num), self.font_big, col,
                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))

    def _draw_pause_overlay(self, surface: pygame.Surface) -> None:
        ov = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        ov.fill((0, 0, 0, 140))
        surface.blit(ov, (0, 0))
        draw_text(surface, "PAUSED", self.font_med,
                  NEON_YELLOW,
                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
        draw_text(surface, "Press P to resume",
                  self.font_small, TEXT_COLOR,
                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30))

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def toggle_pause(self) -> None:
        self.paused = not self.paused

    def restart(self) -> None:
        self.score1 = 0
        self.score2 = 0
        self.paddle1.centre()
        self.paddle2.centre()
        self.match_start_time = _time.time()
        self._start_countdown(1)
        self.paused = False

    def set_fps(self, fps: float) -> None:
        self._current_fps = fps
