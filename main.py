"""
main.py - Entry point for the Pong game.
Initialises Pygame, creates the window, and runs the main loop.
"""

import sys
import time as _time

import pygame

from settings import (
    GameSettings, GameStats,
    SCREEN_WIDTH, SCREEN_HEIGHT, WINDOW_TITLE, FPS_DEFAULT,
    FPS_OPTIONS,
)
from sounds import SoundManager
from menu import MainMenu, MenuState
from game import GameState


class App:
    """Top-level application orchestrator."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)

        self.settings = GameSettings()
        self.stats = GameStats()

        self.fullscreen = self.settings.fullscreen
        self._create_window()

        self.sounds = SoundManager(self.settings)
        self.sounds.update_music_state()

        self.menu = MainMenu(self.settings, self.stats)
        self.game: GameState | None = None

        self.running = True
        self.clock = pygame.time.Clock()
        self.current_fps: float = self.settings.fps

    # ------------------------------------------------------------------
    # Window management
    # ------------------------------------------------------------------
    def _create_window(self) -> None:
        flags = pygame.DOUBLEBUF | pygame.HWSURFACE
        if self.fullscreen:
            flags |= pygame.FULLSCREEN
            self.screen = pygame.display.set_mode((0, 0), flags)
        else:
            self.screen = pygame.display.set_mode(
                (SCREEN_WIDTH, SCREEN_HEIGHT), flags
            )
        self.surface = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = self.settings.fullscreen
        self._create_window()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(self.settings.fps) / 1000.0
            dt = min(dt, 0.05)  # cap to avoid spiral-of-death

            self._handle_events()
            self._update(dt)
            self._draw()

        self._quit()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            # Global key shortcuts
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p and self.game:
                    self.game.toggle_pause()
                    if self.game.paused:
                        self.menu.state = MenuState.PAUSE
                        self.menu.start_transition()
                    continue

                if event.key == pygame.K_r and self.game:
                    self.game.restart()
                    continue

                if event.key == pygame.K_ESCAPE:
                    if self.game and not self.game.paused:
                        self.game.toggle_pause()
                        self.menu.state = MenuState.PAUSE
                        self.menu.start_transition()
                        continue
                    elif self.game and self.game.paused:
                        self.game.toggle_pause()
                        self.menu.state = MenuState.MAIN
                        self.menu.start_transition()
                        self.game = None
                        continue

            # Menu events
            if self.game is None or (self.game and self.game.paused):
                result = self.menu.handle_event(event)
                if result:
                    self._process_menu_result(result)

                # Extra: settings toggles that need click passthrough
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    extra = self.menu.handle_settings_extra_click(event.pos)
                    if extra:
                        self._process_menu_result(extra)

    def _process_menu_result(self, result: dict) -> None:
        action = result.get("action", "")

        if action == "quit":
            self.running = False

        elif action == "start":
            mode = result.get("mode", "single")
            diff = result.get("difficulty", "medium")
            self.game = GameState(
                self.settings, self.stats, self.sounds,
                mode=mode, difficulty=diff,
            )
            self.sounds.play_music()

        elif action == "resume":
            if self.game:
                self.game.paused = False

        elif action == "restart":
            if self.game:
                self.game.restart()

        elif action == "main_menu":
            self.game = None
            self.menu.state = MenuState.MAIN
            self.menu.start_transition()
            self.sounds.stop_music()

        elif action == "setting_changed":
            self.current_fps = self.settings.fps
            if self.settings.fullscreen != self.fullscreen:
                self._toggle_fullscreen()
            self.sounds.update_music_state()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def _update(self, dt: float) -> None:
        if self.game and not self.game.paused:
            self.game.set_fps(self.current_fps)
            result = self.game.update(dt)

            if result and result.get("event") == "game_over":
                won = result.get("won", False)
                self.menu.state = MenuState.WIN if won else MenuState.LOSE
                self.menu.start_transition()
                self.sounds.play("victory")

        # Always update menu visuals (for background)
        if self.game is None or (self.game and self.game.paused):
            self.menu.update(dt)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def _draw(self) -> None:
        if self.game and not self.game.paused:
            self.game.draw(self.surface)
        else:
            self.menu.draw(self.surface)

        # Scale surface to actual window size
        scaled = pygame.transform.smoothscale(
            self.surface, self.screen.get_size()
        )
        self.screen.blit(scaled, (0, 0))
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------
    def _quit(self) -> None:
        self.settings.save()
        self.stats.save()
        pygame.quit()
        sys.exit()


# ======================================================================
# Launch
# ======================================================================
if __name__ == "__main__":
    app = App()
    app.run()
