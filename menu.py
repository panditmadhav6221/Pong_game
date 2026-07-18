"""
menu.py - All menu screens: main menu, settings, controls, credits, etc.
Each screen is a state that the main loop can tick/draw/handle.
"""

import math
import sys
from enum import Enum, auto

import pygame

from settings import (
    GameSettings, GameStats, SCREEN_WIDTH, SCREEN_HEIGHT,
    FPS_OPTIONS, WINNING_SCORE_OPTIONS, AI_DIFFICULTIES,
    NEON_CYAN, NEON_MAGENTA, NEON_GREEN, NEON_YELLOW,
    NEON_RED, NEON_ORANGE, NEON_WHITE, NEON_DIM,
    BG_COLOR, TEXT_COLOR, TEXT_DIM, SHADOW_COLOR,
)
from utils import (
    draw_rounded_rect, draw_text, lerp, clamp,
    AnimatedBackground, with_alpha, glow_color, load_font,
)


# ======================================================================
# Menu states
# ======================================================================
class MenuState(Enum):
    MAIN = auto()
    DIFFICULTY = auto()
    SETTINGS = auto()
    CONTROLS = auto()
    CREDITS = auto()
    PAUSE = auto()
    WIN = auto()
    LOSE = auto()


# ======================================================================
# Button helper
# ======================================================================
class Button:
    """Rounded-rect button with hover animation."""

    def __init__(self, text: str, x: float, y: float,
                 width: int = 320, height: int = 56,
                 color: tuple = NEON_CYAN, font_size: int = 30):
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.center = (int(x), int(y))
        self.text = text
        self.color = color
        self.font = load_font(None, font_size)
        self.hover_t: float = 0.0
        self.hovered: bool = False
        self.pressed: bool = False
        self.press_anim: float = 0.0

    def update(self, dt: float, mx: int, my: int) -> None:
        self.hovered = self.rect.collidepoint(mx, my)
        target = 1.0 if self.hovered else 0.0
        self.hover_t += (target - self.hover_t) * min(1.0, 12 * dt)
        if self.press_anim > 0:
            self.press_anim -= dt * 5

    def draw(self, surface: pygame.Surface) -> None:
        r = self.rect.copy()
        # Hover expansion
        expand = int(self.hover_t * 4)
        r.inflate_ip(expand * 2, expand * 2)

        # Scale on press
        if self.press_anim > 0:
            s = 1 - self.press_anim * 0.08
            nw = int(r.width * s)
            nh = int(r.height * s)
            r = pygame.Rect(0, 0, nw, nh)
            r.center = self.rect.center

        # Glow intensity tied to hover
        gi = int(4 + 8 * self.hover_t)
        gc = tuple(min(255, int(c * (1.0 + 0.3 * self.hover_t)))
                   for c in self.color)

        draw_rounded_rect(surface, gc, r, radius=14,
                          glow=True, glow_radius=gi, glow_color_=gc)

        # Inner fill (slightly darker)
        inner = r.inflate(-4, -4)
        fill_col = tuple(max(0, int(c * 0.35)) for c in self.color)
        pygame.draw.rect(surface, fill_col, inner, border_radius=12)

        # Text
        txt_col = tuple(min(255, int(c * (0.8 + 0.2 * self.hover_t)))
                        for c in NEON_WHITE)
        draw_text(surface, self.text, self.font, txt_col, r.center,
                  shadow=False)

    def is_clicked(self, mx: int, my: int) -> bool:
        return self.rect.collidepoint(mx, my)


# ======================================================================
# Slider helper
# ======================================================================
class Slider:
    """Horizontal slider for numeric options."""

    def __init__(self, x: float, y: float, width: int = 260,
                 options: list | None = None, current_index: int = 0,
                 color: tuple = NEON_CYAN):
        self.rect = pygame.Rect(int(x), int(y), width, 8)
        self.rect.center = (int(x), int(y))
        self.options = options or []
        self.index = current_index
        self.color = color
        self.font = load_font(None, 22)
        self.label = ""

    @property
    def value(self):
        if self.options:
            return self.options[self.index]
        return 0

    def update(self, dt: float, mx: int, my: int) -> None:
        pass  # click-driven

    def handle_click(self, mx: int, my: int) -> bool:
        if self.rect.collidepoint(mx, my):
            ratio = (mx - self.rect.left) / max(1, self.rect.width)
            self.index = int(ratio * len(self.options))
            self.index = clamp(self.index, 0, len(self.options) - 1)
            return True
        return False

    def click_left(self) -> None:
        self.index = max(0, self.index - 1)

    def click_right(self) -> None:
        self.index = min(len(self.options) - 1, self.index + 1)

    def draw(self, surface: pygame.Surface) -> None:
        r = self.rect
        # Track
        pygame.draw.rect(surface, NEON_DIM, r, border_radius=4)
        # Filled portion
        fill_w = int(r.width * self.index / max(1, len(self.options) - 1))
        fill = pygame.Rect(r.x, r.y, fill_w, r.height)
        pygame.draw.rect(surface, self.color, fill, border_radius=4)
        # Knob
        knob_x = r.left + fill_w
        knob_r = 10
        pygame.draw.circle(surface, NEON_WHITE, (knob_x, r.centery), knob_r)
        pygame.draw.circle(surface, self.color, (knob_x, r.centery),
                           knob_r, width=2)
        # Label
        txt = f"{self.label}: {self.value}"
        draw_text(surface, txt, self.font, TEXT_COLOR,
                  (r.centerx, r.y - 18), shadow=False)


# ======================================================================
# Toggle helper
# ======================================================================
class Toggle:
    """ON / OFF toggle switch."""

    def __init__(self, x: float, y: float, label: str,
                 value: bool = True, color: tuple = NEON_GREEN):
        self.x = int(x)
        self.y = int(y)
        self.label = label
        self.value = value
        self.color = color
        self.font = load_font(None, 24)
        self.anim: float = 1.0 if value else 0.0

    def update(self, dt: float) -> None:
        target = 1.0 if self.value else 0.0
        self.anim += (target - self.anim) * min(1.0, 10 * dt)

    def draw(self, surface: pygame.Surface) -> None:
        # Label
        draw_text(surface, self.label, self.font, TEXT_COLOR,
                  (self.x - 80, self.y), shadow=False)
        # Track
        track = pygame.Rect(self.x + 20, self.y - 14, 52, 28)
        track_col = self.color if self.value else NEON_DIM
        pygame.draw.rect(surface, track_col, track, border_radius=14)
        # Knob
        knob_x = int(lerp(track.left + 14, track.right - 14, self.anim))
        pygame.draw.circle(surface, NEON_WHITE, (knob_x, self.y), 10)

    def handle_click(self, mx: int, my: int) -> bool:
        track = pygame.Rect(self.x + 20, self.y - 14, 52, 28)
        if track.collidepoint(mx, my):
            self.value = not self.value
            return True
        return False


# ======================================================================
# Main menu screen
# ======================================================================
class MainMenu:
    """Full main-menu screen with sub-state navigation."""

    def __init__(self, settings: GameSettings, stats: GameStats):
        self.settings = settings
        self.stats = stats
        self.state = MenuState.MAIN
        self.bg = AnimatedBackground(SCREEN_WIDTH, SCREEN_HEIGHT, 50)
        self.font_title = load_font(None, 72)
        self.font_sub = load_font(None, 26)
        self.font_small = load_font(None, 20)
        self.transition_alpha: float = 255.0
        self.transitioning: bool = True
        self.selected_difficulty: str = settings.difficulty
        self.time: float = 0.0

        # Pre-build buttons for every sub-screen
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        bw, bh = 320, 52

        self.main_buttons: list[Button] = [
            Button("Single Player", cx, cy - 80, bw, bh, NEON_CYAN),
            Button("Multiplayer", cx, cy - 14, bw, bh, NEON_MAGENTA),
            Button("Settings", cx, cy + 52, bw, bh, NEON_YELLOW),
            Button("Controls", cx, cy + 118, bw, bh, NEON_GREEN),
            Button("Credits", cx, cy + 184, bw, bh, NEON_ORANGE),
            Button("Exit", cx, cy + 250, bw, bh, NEON_RED),
        ]

        self.difficulty_buttons: list[Button] = [
            Button("Easy", cx, cy - 50, bw, bh, NEON_GREEN),
            Button("Medium", cx, cy + 16, bw, bh, NEON_YELLOW),
            Button("Hard", cx, cy + 82, bw, bh, NEON_RED),
            Button("Back", cx, cy + 180, bw, bh, NEON_DIM),
        ]

        self.pause_buttons: list[Button] = [
            Button("Resume", cx, cy - 50, bw, bh, NEON_GREEN),
            Button("Restart", cx, cy + 16, bw, bh, NEON_YELLOW),
            Button("Settings", cx, cy + 82, bw, bh, NEON_CYAN),
            Button("Main Menu", cx, cy + 148, bw, bh, NEON_RED),
        ]

        self.end_buttons: list[Button] = [
            Button("Play Again", cx, cy + 60, bw, bh, NEON_GREEN),
            Button("Main Menu", cx, cy + 130, bw, bh, NEON_RED),
        ]

        # Settings screen elements
        self.toggles = [
            Toggle(cx - 60, cy - 80, "Sound", settings.sound_on, NEON_GREEN),
            Toggle(cx - 60, cy - 30, "Music", settings.music_on, NEON_GREEN),
        ]

        self.fps_slider = Slider(cx, cy + 50, 260, FPS_OPTIONS,
                                 FPS_OPTIONS.index(settings.fps)
                                 if settings.fps in FPS_OPTIONS else 1,
                                 NEON_CYAN)
        self.fps_slider.label = "FPS"

        self.score_slider = Slider(cx, cy + 120, 260,
                                   WINNING_SCORE_OPTIONS,
                                   WINNING_SCORE_OPTIONS.index(
                                       settings.winning_score)
                                   if settings.winning_score
                                   in WINNING_SCORE_OPTIONS else 3,
                                   NEON_YELLOW)
        self.score_slider.label = "Win Score"

        self.settings_back = Button("Back", cx, cy + 220, bw, bh, NEON_DIM)

        # Return value — set when a game-start action is chosen
        self.return_value: dict | None = None

    # ------------------------------------------------------------------
    # Reset transition
    # ------------------------------------------------------------------
    def start_transition(self) -> None:
        self.transition_alpha = 255.0
        self.transitioning = True

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> dict | None:
        """Return a dict describing the user's action, or None."""
        if event.type == pygame.QUIT:
            return {"action": "quit"}

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.state == MenuState.MAIN:
                return {"action": "quit"}
            elif self.state == MenuState.SETTINGS:
                self.settings.save()
                self.state = MenuState.MAIN
                self.start_transition()
            else:
                self.state = MenuState.MAIN
                self.start_transition()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            return self._handle_click(mx, my)

        return None

    def _handle_click(self, mx: int, my: int) -> dict | None:
        if self.state == MenuState.MAIN:
            return self._handle_main(mx, my)
        elif self.state == MenuState.DIFFICULTY:
            return self._handle_difficulty(mx, my)
        elif self.state == MenuState.SETTINGS:
            return self._handle_settings(mx, my)
        elif self.state == MenuState.PAUSE:
            return self._handle_pause(mx, my)
        elif self.state in (MenuState.WIN, MenuState.LOSE):
            return self._handle_end(mx, my)
        return None

    # --- sub-handlers ---------------------------------------------------
    def _handle_main(self, mx: int, my: int) -> dict | None:
        btns = self.main_buttons
        if btns[0].is_clicked(mx, my):  # Single Player
            self.state = MenuState.DIFFICULTY
            self.start_transition()
            return None
        if btns[1].is_clicked(mx, my):  # Multiplayer
            return {"action": "start", "mode": "multiplayer",
                    "difficulty": self.selected_difficulty}
        if btns[2].is_clicked(mx, my):  # Settings
            self.state = MenuState.SETTINGS
            self.start_transition()
            return None
        if btns[3].is_clicked(mx, my):  # Controls
            self.state = MenuState.CONTROLS
            self.start_transition()
            return None
        if btns[4].is_clicked(mx, my):  # Credits
            self.state = MenuState.CREDITS
            self.start_transition()
            return None
        if btns[5].is_clicked(mx, my):  # Exit
            return {"action": "quit"}
        return None

    def _handle_difficulty(self, mx: int, my: int) -> dict | None:
        btns = self.difficulty_buttons
        difficulties = ["easy", "medium", "hard"]
        for i, diff in enumerate(difficulties):
            if btns[i].is_clicked(mx, my):
                self.selected_difficulty = diff
                self.settings.difficulty = diff
                self.settings.save()
                return {"action": "start", "mode": "single",
                        "difficulty": diff}
        if btns[3].is_clicked(mx, my):  # Back
            self.state = MenuState.MAIN
            self.start_transition()
        return None

    def _handle_settings(self, mx: int, my: int) -> dict | None:
        for t in self.toggles:
            if t.handle_click(mx, my):
                if "Sound" in t.label:
                    self.settings.sound_on = t.value
                elif "Music" in t.label:
                    self.settings.music_on = t.value
                self.settings.save()
                return {"action": "setting_changed"}

        if self.fps_slider.handle_click(mx, my):
            self.settings.fps = self.fps_slider.value
            self.settings.save()
            return {"action": "setting_changed"}

        if self.score_slider.handle_click(mx, my):
            self.settings.winning_score = self.score_slider.value
            self.settings.save()

        if self.settings_back.is_clicked(mx, my):
            self.settings.save()
            self.state = MenuState.MAIN
            self.start_transition()

        return None

    def _handle_pause(self, mx: int, my: int) -> dict | None:
        btns = self.pause_buttons
        if btns[0].is_clicked(mx, my):
            return {"action": "resume"}
        if btns[1].is_clicked(mx, my):
            return {"action": "restart"}
        if btns[2].is_clicked(mx, my):
            self.state = MenuState.SETTINGS
            self.start_transition()
            return None
        if btns[3].is_clicked(mx, my):
            return {"action": "main_menu"}
        return None

    def _handle_end(self, mx: int, my: int) -> dict | None:
        btns = self.end_buttons
        if btns[0].is_clicked(mx, my):
            return {"action": "restart"}
        if btns[1].is_clicked(mx, my):
            return {"action": "main_menu"}
        return None

    # ------------------------------------------------------------------
    # Update & draw
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.time += dt
        self.bg.update(dt)

        mx, my = pygame.mouse.get_pos()

        # Fade in
        if self.transitioning:
            self.transition_alpha -= dt * 600
            if self.transition_alpha <= 0:
                self.transition_alpha = 0
                self.transitioning = False

        # Update buttons based on current state
        for btn in self._current_buttons():
            btn.update(dt, mx, my)

        for t in self.toggles:
            t.update(dt)

        self.fps_slider.update(dt, mx, my)
        self.score_slider.update(dt, mx, my)

    def _current_buttons(self) -> list[Button]:
        if self.state == MenuState.MAIN:
            return self.main_buttons
        elif self.state == MenuState.DIFFICULTY:
            return self.difficulty_buttons
        elif self.state == MenuState.PAUSE:
            return self.pause_buttons
        elif self.state in (MenuState.WIN, MenuState.LOSE):
            return self.end_buttons
        return []

    def draw(self, surface: pygame.Surface) -> None:
        # Background
        surface.fill(BG_COLOR)
        self.bg.draw(surface)

        # Centre line (decorative)
        for y in range(0, SCREEN_HEIGHT, 24):
            pygame.draw.line(surface, (30, 40, 60),
                             (SCREEN_WIDTH // 2, y),
                             (SCREEN_WIDTH // 2, y + 12), 2)

        if self.state == MenuState.MAIN:
            self._draw_main(surface)
        elif self.state == MenuState.DIFFICULTY:
            self._draw_difficulty(surface)
        elif self.state == MenuState.SETTINGS:
            self._draw_settings(surface)
        elif self.state == MenuState.CONTROLS:
            self._draw_controls(surface)
        elif self.state == MenuState.CREDITS:
            self._draw_credits(surface)
        elif self.state == MenuState.PAUSE:
            self._draw_pause(surface)
        elif self.state == MenuState.WIN:
            self._draw_end(surface, True)
        elif self.state == MenuState.LOSE:
            self._draw_end(surface, False)

        # Transition overlay
        if self.transition_alpha > 0:
            ov = pygame.Surface(
                (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
            )
            ov.fill((0, 0, 0, int(self.transition_alpha)))
            surface.blit(ov, (0, 0))

    # --- sub-draws ------------------------------------------------------
    def _draw_main(self, surface: pygame.Surface) -> None:
        # Title with pulsing glow
        pulse = 0.85 + 0.15 * math.sin(self.time * 3)
        title_col = tuple(int(c * pulse) for c in NEON_CYAN)
        draw_text(surface, "P O N G", self.font_title, title_col,
                  (SCREEN_WIDTH // 2, 100), shadow=True)

        draw_text(surface, "Neon Edition", self.font_sub,
                  with_alpha(NEON_MAGENTA, 180),
                  (SCREEN_WIDTH // 2, 160), shadow=False)

        # Stats bar
        sy = SCREEN_HEIGHT - 50
        draw_text(surface,
                  f"Wins: {self.stats.total_wins}   "
                  f"Matches: {self.stats.total_matches}   "
                  f"High Score: {self.stats.high_score}",
                  self.font_small, TEXT_DIM,
                  (SCREEN_WIDTH // 2, sy), shadow=False)

        for btn in self.main_buttons:
            btn.draw(surface)

    def _draw_difficulty(self, surface: pygame.Surface) -> None:
        draw_text(surface, "SELECT DIFFICULTY", self.font_sub,
                  NEON_WHITE, (SCREEN_WIDTH // 2, 100), shadow=True)

        # Highlight current selection
        labels = ["easy", "medium", "hard"]
        for i, lbl in enumerate(labels):
            if lbl == self.selected_difficulty:
                r = self.difficulty_buttons[i].rect
                pygame.draw.rect(surface, with_alpha(NEON_GREEN, 40),
                                 r.inflate(20, 10), border_radius=16)

        for btn in self.difficulty_buttons:
            btn.draw(surface)

    def _draw_settings(self, surface: pygame.Surface) -> None:
        draw_text(surface, "SETTINGS", self.font_sub,
                  NEON_WHITE, (SCREEN_WIDTH // 2, 80), shadow=True)

        for t in self.toggles:
            t.draw(surface)

        self.fps_slider.draw(surface)
        self.score_slider.draw(surface)

        # Fullscreen toggle
        cx = SCREEN_WIDTH // 2
        fs_text = ("Windowed" if self.settings.fullscreen
                   else "Fullscreen")
        fs_btn = Button(fs_text, cx, SCREEN_HEIGHT // 2 + 180,
                        260, 44, NEON_ORANGE, 24)
        mx, my = pygame.mouse.get_pos()
        fs_btn.update(0, mx, my)
        fs_btn.draw(surface)

        # Check click on fullscreen button area
        self._fs_btn_rect = fs_btn.rect

        self.settings_back.draw(surface)

    def _draw_controls(self, surface: pygame.Surface) -> None:
        draw_text(surface, "CONTROLS", self.font_sub,
                  NEON_WHITE, (SCREEN_WIDTH // 2, 80), shadow=True)

        lines = [
            ("Player 1", NEON_CYAN),
            ("W / S  —  Move Up / Down", TEXT_COLOR),
            ("", TEXT_COLOR),
            ("Player 2", NEON_MAGENTA),
            ("↑ / ↓  —  Move Up / Down", TEXT_COLOR),
            ("", TEXT_COLOR),
            ("General", NEON_GREEN),
            ("P  —  Pause", TEXT_COLOR),
            ("R  —  Restart", TEXT_COLOR),
            ("ESC  —  Back / Menu", TEXT_COLOR),
        ]

        y = 160
        for text, col in lines:
            if text:
                draw_text(surface, text, self.font_small, col,
                          (SCREEN_WIDTH // 2, y), shadow=False)
            y += 36

        btn = Button("Back", SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80,
                     260, 48, NEON_DIM)
        mx, my = pygame.mouse.get_pos()
        btn.update(0, mx, my)
        btn.draw(surface)
        self._back_btn = btn

    def _draw_credits(self, surface: pygame.Surface) -> None:
        draw_text(surface, "CREDITS", self.font_sub,
                  NEON_WHITE, (SCREEN_WIDTH // 2, 80), shadow=True)

        credits = [
            ("Game Design & Development", NEON_CYAN),
            ("Built with Python & Pygame", TEXT_COLOR),
            ("", TEXT_COLOR),
            ("PONG — Neon Edition", NEON_MAGENTA),
            ("A modern tribute to the classic.", TEXT_DIM),
            ("", TEXT_COLOR),
            ("Thanks for playing!", NEON_GREEN),
        ]

        y = 180
        for text, col in credits:
            if text:
                draw_text(surface, text, self.font_small, col,
                          (SCREEN_WIDTH // 2, y), shadow=False)
            y += 36

        btn = Button("Back", SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80,
                     260, 48, NEON_DIM)
        mx, my = pygame.mouse.get_pos()
        btn.update(0, mx, my)
        btn.draw(surface)
        self._back_btn = btn

    def _draw_pause(self, surface: pygame.Surface) -> None:
        # Dim overlay
        ov = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        ov.fill((0, 0, 0, 160))
        surface.blit(ov, (0, 0))

        draw_text(surface, "PAUSED", self.font_title,
                  NEON_YELLOW, (SCREEN_WIDTH // 2, 140), shadow=True)

        for btn in self.pause_buttons:
            btn.draw(surface)

    def _draw_end(self, surface: pygame.Surface, won: bool) -> None:
        ov = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        ov.fill((0, 0, 0, 180))
        surface.blit(ov, (0, 0))

        col = NEON_GREEN if won else NEON_RED
        text = "YOU WIN!" if won else "YOU LOSE"
        draw_text(surface, text, self.font_title, col,
                  (SCREEN_WIDTH // 2, 160), shadow=True)

        for btn in self.end_buttons:
            btn.draw(surface)

    # ------------------------------------------------------------------
    # Settings screen click passthrough (for fullscreen button)
    # ------------------------------------------------------------------
    def handle_settings_extra_click(self, pos: tuple) -> dict | None:
        if self.state == MenuState.SETTINGS and hasattr(self, '_fs_btn_rect'):
            if self._fs_btn_rect.collidepoint(pos):
                self.settings.toggle_fullscreen()
                return {"action": "setting_changed"}
        return None
