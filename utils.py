"""
utils.py - Utility functions and helpers for the Pong game.
Handles interpolation, drawing helpers, file I/O, and math utilities.
"""

import math
import json
import os
import random
from pathlib import Path

import pygame


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SOUNDS_DIR = ASSETS_DIR / "sounds"
FONTS_DIR = ASSETS_DIR / "fonts"
IMAGES_DIR = ASSETS_DIR / "images"
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------
def lerp_color(c1: tuple, c2: tuple, t: float) -> tuple:
    """Linearly interpolate between two RGB(A) colours."""
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def with_alpha(color: tuple, alpha: int) -> tuple:
    """Return an RGBA colour with the given alpha."""
    if len(color) == 3:
        return (*color, max(0, min(255, alpha)))
    return (*color[:3], max(0, min(255, alpha)))


def glow_color(color: tuple, intensity: float = 1.5) -> tuple:
    """Brighten a colour for glow effects."""
    return tuple(min(255, int(c * intensity)) for c in color[:3])


# ---------------------------------------------------------------------------
# Math helpers
# ---------------------------------------------------------------------------
def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation."""
    return a + (b - a) * max(0.0, min(1.0, t))


def clamp(value: float, low: float, high: float) -> float:
    """Clamp *value* between *low* and *high*."""
    return max(low, min(high, value))


def distance(p1: tuple, p2: tuple) -> float:
    """Euclidean distance between two points."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def random_range(low: float, high: float) -> float:
    """Return a random float in [low, high]."""
    return random.uniform(low, high)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
def draw_rounded_rect(surface: pygame.Surface, color: tuple,
                      rect: pygame.Rect, radius: int = 12,
                      glow: bool = False, glow_radius: int = 6,
                      glow_color_: tuple | None = None) -> None:
    """Draw a rounded rectangle with optional glow."""
    if glow:
        gc = glow_color_ or glow_color(color)
        for i in range(glow_radius, 0, -1):
            alpha = int(60 * (1 - i / glow_radius))
            s = pygame.Surface(
                (rect.width + i * 2, rect.height + i * 2), pygame.SRCALPHA
            )
            pygame.draw.rect(s, with_alpha(gc, alpha),
                             s.get_rect(), border_radius=radius + i)
            surface.blit(s, (rect.x - i, rect.y - i))
    pygame.draw.rect(surface, color, rect, border_radius=radius)


def draw_glow_circle(surface: pygame.Surface, color: tuple,
                     center: tuple, radius: int,
                     glow_radius: int = 10) -> None:
    """Draw a circle with a soft glow around it."""
    for i in range(glow_radius, 0, -1):
        alpha = int(80 * (1 - i / glow_radius))
        s = pygame.Surface(
            (radius * 2 + i * 2, radius * 2 + i * 2), pygame.SRCALPHA
        )
        pygame.draw.circle(s, with_alpha(glow_color(color), alpha),
                           (radius + i, radius + i), radius + i)
        surface.blit(s, (center[0] - radius - i, center[1] - radius - i))
    pygame.draw.circle(surface, color, center, radius)


def draw_glow_line(surface: pygame.Surface, color: tuple,
                   start: tuple, end: tuple, width: int = 2,
                   glow_radius: int = 6) -> None:
    """Draw a line with a glow effect."""
    for i in range(glow_radius, 0, -1):
        alpha = int(50 * (1 - i / glow_radius))
        s = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        pygame.draw.line(s, with_alpha(glow_color(color), alpha),
                         start, end, width + i * 2)
        surface.blit(s, (0, 0))
    pygame.draw.line(surface, color, start, end, width)


def draw_text(surface: pygame.Surface, text: str, font: pygame.font.Font,
              color: tuple, center: tuple, shadow: bool = True,
              shadow_color: tuple = (0, 0, 0), shadow_offset: int = 2) -> pygame.Rect:
    """Draw text centred at *center* with an optional drop-shadow."""
    if shadow:
        sh = font.render(text, True, shadow_color)
        sr = sh.get_rect(center=(center[0] + shadow_offset,
                                 center[1] + shadow_offset))
        surface.blit(sh, sr)
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=center)
    surface.blit(surf, rect)
    return rect


# ---------------------------------------------------------------------------
# Particle helpers
# ---------------------------------------------------------------------------
class Particle:
    """Lightweight particle for explosion effects."""

    __slots__ = (
        "x", "y", "vx", "vy", "life", "max_life",
        "color", "size", "alive",
    )

    def __init__(self, x: float, y: float, color: tuple,
                 speed: float = 200.0, life: float = 0.6):
        angle = random.uniform(0, 2 * math.pi)
        spd = random.uniform(speed * 0.3, speed)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * spd
        self.vy = math.sin(angle) * spd
        self.life = life
        self.max_life = life
        self.color = color
        self.size = random.uniform(2, 5)
        self.alive = True

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.96
        self.vy *= 0.96
        self.life -= dt
        if self.life <= 0:
            self.alive = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.alive:
            return
        alpha = int(255 * (self.life / self.max_life))
        sz = max(1, int(self.size * (self.life / self.max_life)))
        c = with_alpha(self.color, alpha)
        s = pygame.Surface((sz * 2, sz * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, c, (sz, sz), sz)
        surface.blit(s, (int(self.x) - sz, int(self.y) - sz))


class ParticleSystem:
    """Manages a pool of particles."""

    def __init__(self):
        self.particles: list[Particle] = []

    def emit(self, x: float, y: float, color: tuple,
             count: int = 20, speed: float = 200.0,
             life: float = 0.6) -> None:
        for _ in range(count):
            self.particles.append(Particle(x, y, color, speed, life))

    def update(self, dt: float) -> None:
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

    def draw(self, surface: pygame.Surface) -> None:
        for p in self.particles:
            p.draw(surface)


# ---------------------------------------------------------------------------
# Screen-shake helper
# ---------------------------------------------------------------------------
class ScreenShake:
    """Produces a decaying screen-shake offset."""

    def __init__(self):
        self.intensity: float = 0.0
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0
        self.decay: float = 8.0

    def trigger(self, intensity: float = 6.0) -> None:
        self.intensity = max(self.intensity, intensity)

    def update(self, dt: float) -> None:
        if self.intensity > 0.1:
            self.offset_x = random.uniform(-self.intensity, self.intensity)
            self.offset_y = random.uniform(-self.intensity, self.intensity)
            self.intensity *= max(0, 1 - self.decay * dt)
        else:
            self.intensity = 0.0
            self.offset_x = 0.0
            self.offset_y = 0.0

    def apply(self, surface: pygame.Surface,
              target: pygame.Surface) -> None:
        """Blit *surface* onto *target* with the current offset."""
        target.blit(surface, (int(self.offset_x), int(self.offset_y)))


# ---------------------------------------------------------------------------
# JSON file helpers
# ---------------------------------------------------------------------------
def load_json(filepath: Path, default: dict | None = None) -> dict:
    """Load a JSON file; return *default* if missing or corrupt."""
    default = default or {}
    try:
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as fh:
                return json.load(fh)
    except (json.JSONDecodeError, OSError):
        pass
    return default


def save_json(filepath: Path, data: dict) -> None:
    """Atomically save *data* as JSON."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    tmp = filepath.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    tmp.replace(filepath)


# ---------------------------------------------------------------------------
# Font loader
# ---------------------------------------------------------------------------
def load_font(name: str | None, size: int) -> pygame.font.Font:
    """Try to load a TTF font; fall back to the pygame default."""
    if name:
        try:
            path = FONTS_DIR / name
            if path.exists():
                return pygame.font.Font(str(path), size)
        except Exception:
            pass
    return pygame.font.Font(None, size)


# ---------------------------------------------------------------------------
# Animated background
# ---------------------------------------------------------------------------
class AnimatedBackground:
    """Subtle floating particles in the background."""

    def __init__(self, width: int, height: int, count: int = 40):
        self.width = width
        self.height = height
        self.dots: list[list] = []
        for _ in range(count):
            self.dots.append([
                random.uniform(0, width),
                random.uniform(0, height),
                random.uniform(10, 40),
                random.uniform(0.2, 0.8),
                random.uniform(-8, 8),
                random.uniform(-8, 8),
            ])

    def update(self, dt: float) -> None:
        for d in self.dots:
            d[0] += d[4] * dt
            d[1] += d[5] * dt
            if d[0] < -20:
                d[0] = self.width + 20
            elif d[0] > self.width + 20:
                d[0] = -20
            if d[1] < -20:
                d[1] = self.height + 20
            elif d[1] > self.height + 20:
                d[1] = -20

    def draw(self, surface: pygame.Surface) -> None:
        for d in self.dots:
            alpha = int(40 * d[3])
            sz = int(d[2])
            s = pygame.Surface((sz * 2, sz * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (100, 180, 255, alpha), (sz, sz), sz)
            surface.blit(s, (int(d[0]) - sz, int(d[1]) - sz))


# ---------------------------------------------------------------------------
# Timer utility
# ---------------------------------------------------------------------------
class Timer:
    """Simple countdown / interval timer."""

    def __init__(self, duration: float = 1.0, repeating: bool = False):
        self.duration = duration
        self.repeating = repeating
        self.elapsed: float = 0.0
        self.finished: bool = False

    def reset(self) -> None:
        self.elapsed = 0.0
        self.finished = False

    def update(self, dt: float) -> bool:
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.finished = True
            if self.repeating:
                self.elapsed -= self.duration
                return True
        return self.finished and not self.repeating

    @property
    def progress(self) -> float:
        return clamp(self.elapsed / self.duration, 0.0, 1.0)
