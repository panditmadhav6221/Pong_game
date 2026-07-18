"""
settings.py - Game configuration, constants, and persistent settings.
All tuneable values live here so the rest of the codebase stays clean.
"""

from pathlib import Path

from utils import load_json, save_json, DATA_DIR

# ---------------------------------------------------------------------------
# Window / display
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS_DEFAULT = 60
FPS_OPTIONS = [30, 60, 120, 144, 240]
WINDOW_TITLE = "PONG  —  Neon Edition"

# ---------------------------------------------------------------------------
# Gameplay
# ---------------------------------------------------------------------------
WINNING_SCORE_DEFAULT = 10
WINNING_SCORE_OPTIONS = [3, 5, 7, 10, 15, 21]

PADDLE_WIDTH = 16
PADDLE_HEIGHT = 100
PADDLE_SPEED = 480          # pixels / second
PADDLE_ACCELERATION = 1800  # pixels / second²
PADDLE_MARGIN = 40          # distance from edge

BALL_RADIUS = 10
BALL_BASE_SPEED = 520       # pixels / second
BALL_SPEED_INCREMENT = 18   # added on each paddle hit
BALL_MAX_SPEED = 1100

COUNTDOWN_DURATION = 3.0    # seconds

# ---------------------------------------------------------------------------
# Colours — neon palette
# ---------------------------------------------------------------------------
BG_COLOR = (10, 10, 18)
BG_DARK = (6, 6, 12)
NEON_CYAN = (0, 240, 255)
NEON_MAGENTA = (255, 0, 200)
NEON_GREEN = (0, 255, 140)
NEON_YELLOW = (255, 230, 50)
NEON_RED = (255, 50, 70)
NEON_ORANGE = (255, 160, 40)
NEON_WHITE = (220, 230, 255)
NEON_DIM = (60, 70, 90)
MIDLINE_COLOR = (40, 50, 70)
TEXT_COLOR = (200, 210, 230)
TEXT_DIM = (120, 130, 150)
SHADOW_COLOR = (0, 0, 0)

# ---------------------------------------------------------------------------
# AI difficulties
# ---------------------------------------------------------------------------
AI_DIFFICULTIES = {
    "easy": {
        "reaction_delay": 0.18,
        "speed_factor": 0.55,
        "error_margin": 60,
        "predictiveness": 0.2,
    },
    "medium": {
        "reaction_delay": 0.08,
        "speed_factor": 0.78,
        "error_margin": 25,
        "predictiveness": 0.6,
    },
    "hard": {
        "reaction_delay": 0.02,
        "speed_factor": 0.96,
        "error_margin": 6,
        "predictiveness": 0.9,
    },
}

# ---------------------------------------------------------------------------
# Persistent settings (saved to JSON)
# ---------------------------------------------------------------------------
_SETTINGS_PATH = DATA_DIR / "settings.json"

_DEFAULT_SETTINGS: dict = {
    "sound_on": True,
    "music_on": True,
    "fullscreen": False,
    "fps": FPS_DEFAULT,
    "winning_score": WINNING_SCORE_DEFAULT,
    "difficulty": "medium",
}


class GameSettings:
    """Singleton-ish container for all user-adjustable settings."""

    def __init__(self):
        self.data: dict = {**_DEFAULT_SETTINGS}
        self.load()

    # -- persistence -------------------------------------------------------
    def load(self) -> None:
        saved = load_json(_SETTINGS_PATH, {})
        for k, v in _DEFAULT_SETTINGS.items():
            self.data[k] = saved.get(k, v)

    def save(self) -> None:
        save_json(_SETTINGS_PATH, self.data)

    # -- accessors ---------------------------------------------------------
    @property
    def sound_on(self) -> bool:
        return self.data["sound_on"]

    @sound_on.setter
    def sound_on(self, value: bool) -> None:
        self.data["sound_on"] = value

    @property
    def music_on(self) -> bool:
        return self.data["music_on"]

    @music_on.setter
    def music_on(self, value: bool) -> None:
        self.data["music_on"] = value

    @property
    def fullscreen(self) -> bool:
        return self.data["fullscreen"]

    @fullscreen.setter
    def fullscreen(self, value: bool) -> None:
        self.data["fullscreen"] = value

    @property
    def fps(self) -> int:
        return int(self.data["fps"])

    @fps.setter
    def fps(self, value: int) -> None:
        self.data["fps"] = value

    @property
    def winning_score(self) -> int:
        return int(self.data["winning_score"])

    @winning_score.setter
    def winning_score(self, value: int) -> None:
        self.data["winning_score"] = value

    @property
    def difficulty(self) -> str:
        return self.data["difficulty"]

    @difficulty.setter
    def difficulty(self, value: str) -> None:
        self.data["difficulty"] = value

    def toggle_sound(self) -> bool:
        self.sound_on = not self.sound_on
        self.save()
        return self.sound_on

    def toggle_music(self) -> bool:
        self.music_on = not self.music_on
        self.save()
        return self.music_on

    def toggle_fullscreen(self) -> bool:
        self.fullscreen = not self.fullscreen
        self.save()
        return self.fullscreen


# ---------------------------------------------------------------------------
# Persistent statistics
# ---------------------------------------------------------------------------
_STATS_PATH = DATA_DIR / "stats.json"

_DEFAULT_STATS: dict = {
    "high_score": 0,
    "total_wins": 0,
    "total_matches": 0,
    "total_time_played": 0.0,
}


class GameStats:
    """Tracks and persists player statistics."""

    def __init__(self):
        self.data: dict = {**_DEFAULT_STATS}
        self.load()

    def load(self) -> None:
        saved = load_json(_STATS_PATH, {})
        for k, v in _DEFAULT_STATS.items():
            self.data[k] = saved.get(k, v)

    def save(self) -> None:
        save_json(_STATS_PATH, self.data)

    def record_match(self, won: bool, score: int, elapsed: float) -> None:
        self.data["total_matches"] += 1
        if won:
            self.data["total_wins"] += 1
        self.data["high_score"] = max(self.data["high_score"], score)
        self.data["total_time_played"] += elapsed
        self.save()

    @property
    def high_score(self) -> int:
        return int(self.data["high_score"])

    @property
    def total_wins(self) -> int:
        return int(self.data["total_wins"])

    @property
    def total_matches(self) -> int:
        return int(self.data["total_matches"])

    @property
    def total_time_played(self) -> float:
        return float(self.data["total_time_played"])
