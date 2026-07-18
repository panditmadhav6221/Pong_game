"""
sounds.py - Sound and music manager.
Synthesises retro sounds via pygame.mixer so no external files are required.
Falls back gracefully when audio hardware is unavailable.
"""

import math
import random
import struct
import io

import pygame

from settings import GameSettings


class SoundManager:
    """Centralised manager for all game audio."""

    def __init__(self, settings: GameSettings):
        self.settings = settings
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music_loaded = False
        self._initialised = False
        self._init_audio()

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------
    def _init_audio(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
                pygame.mixer.init()
            self._initialised = True
        except Exception:
            self._initialised = False
            return

        self._generate_sounds()
        self._generate_music()

    # ------------------------------------------------------------------
    # Procedural sound generation (no files needed)
    # ------------------------------------------------------------------
    @staticmethod
    def _make_wave(frequency: float, duration: float, volume: float = 0.5,
                   wave_type: str = "sine", fade_out: float = 0.0) -> pygame.mixer.Sound:
        """Create a Sound from raw samples."""
        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        buf = bytearray(n_samples * 2)  # 16-bit mono

        for i in range(n_samples):
            t = i / sample_rate
            if wave_type == "sine":
                val = math.sin(2 * math.pi * frequency * t)
            elif wave_type == "square":
                val = 1.0 if math.sin(2 * math.pi * frequency * t) >= 0 else -1.0
            elif wave_type == "noise":
                val = random.uniform(-1, 1)
            else:
                val = math.sin(2 * math.pi * frequency * t)

            # fade-out envelope
            if fade_out > 0:
                remaining = duration - t
                if remaining < fade_out:
                    val *= remaining / fade_out

            val = max(-1.0, min(1.0, val * volume))
            sample = int(val * 32767)
            struct.pack_into("<h", buf, i * 2, sample)

        sound = pygame.mixer.Sound(buffer=bytes(buf))
        return sound

    def _generate_sounds(self) -> None:
        if not self._initialised:
            return

        # Paddle hit — short bright ping
        self.sounds["paddle_hit"] = self._make_wave(
            660, 0.08, 0.45, "sine", fade_out=0.04
        )
        # Wall bounce — slightly lower
        self.sounds["wall_bounce"] = self._make_wave(
            440, 0.06, 0.30, "sine", fade_out=0.03
        )
        # Score — descending tone
        self.sounds["score"] = self._make_wave(
            220, 0.35, 0.50, "square", fade_out=0.20
        )
        # Victory — rising arpeggio baked into a longer sound
        self.sounds["victory"] = self._make_wave(
            880, 0.60, 0.45, "sine", fade_out=0.30
        )
        # Menu select click
        self.sounds["click"] = self._make_wave(
            1200, 0.04, 0.25, "sine", fade_out=0.02
        )
        # Menu hover
        self.sounds["hover"] = self._make_wave(
            900, 0.03, 0.15, "sine", fade_out=0.01
        )

    def _generate_music(self) -> None:
        """Generate a simple procedural background beat."""
        if not self._initialised:
            return

        sample_rate = 44100
        bpm = 100
        beat_dur = 60.0 / bpm
        bars = 4
        total_dur = beat_dur * 4 * bars
        n_samples = int(sample_rate * total_dur)
        buf = bytearray(n_samples * 2)

        for i in range(n_samples):
            t = i / sample_rate
            beat_pos = t / beat_dur
            bar_pos = beat_pos % 4

            # Kick on beats 0, 2
            kick = 0.0
            for b in [0.0, 2.0]:
                dt_b = beat_pos - int(beat_pos / 4) * 4 - b
                if dt_b < 0:
                    dt_b += 4
                if 0 <= dt_b < 0.15:
                    freq = 150 * math.exp(-dt_b * 20)
                    kick = math.sin(2 * math.pi * freq * t) * (1 - dt_b / 0.15) * 0.3

            # Hi-hat on every beat
            hh = 0.0
            dt_h = beat_pos % 1.0
            if dt_h < 0.04:
                hh = random.uniform(-1, 1) * (1 - dt_h / 0.04) * 0.08

            # Sub-bass pad
            bass_freq = 55
            bass = math.sin(2 * math.pi * bass_freq * t) * 0.12

            # Ambient pad
            pad = (math.sin(2 * math.pi * 110 * t) * 0.04 +
                   math.sin(2 * math.pi * 165 * t) * 0.03)

            sample = kick + hh + bass + pad
            sample = max(-1.0, min(1.0, sample))
            struct.pack_into("<h", buf, i * 2, int(sample * 32767))

        try:
            # Convert to stereo for mixer compatibility
            mono_sound = pygame.mixer.Sound(buffer=bytes(buf))
            stereo_buf = bytearray(n_samples * 4)
            for i in range(n_samples):
                val = struct.unpack_from("<h", buf, i * 2)[0]
                struct.pack_into("<hh", stereo_buf, i * 4, val, val)
            self.music_sound = pygame.mixer.Sound(buffer=bytes(stereo_buf))
            self.music_sound.set_volume(0.25)
            self.music_loaded = True
        except Exception:
            self.music_loaded = False

    # ------------------------------------------------------------------
    # Playback
    # ------------------------------------------------------------------
    def play(self, name: str) -> None:
        if not self._initialised or not self.settings.sound_on:
            return
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def play_music(self) -> None:
        if not self._initialised or not self.settings.music_on:
            return
        if self.music_loaded:
            self.music_sound.play(loops=-1)

    def stop_music(self) -> None:
        if self._initialised:
            pygame.mixer.stop()

    def update_music_state(self) -> None:
        """Sync music playback with the current setting."""
        if self.settings.music_on:
            if not pygame.mixer.get_busy():
                self.play_music()
        else:
            self.stop_music()
