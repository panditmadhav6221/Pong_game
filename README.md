
# PONG — Neon Edition

A modern, polished recreation of the classic Pong game, built with **Python** and **Pygame**. Featuring a neon UI, procedural audio, AI opponents, particle effects, and a full menu system.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-2.5+-green?logo=pygame&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Features

### Gameplay
- Classic two-paddle Pong with realistic ball physics
- **Single Player** (vs AI) and **Multiplayer** (local 2-player) modes
- Countdown before each round
- Ball speed gradually increases with each paddle hit
- First to 10 (configurable) wins
- Paddle hit effects, screen shake, particle explosions, ball trail

### AI Opponent
- Three difficulty levels: **Easy**, **Medium**, **Hard**
- Natural movement with reaction delay, prediction, and jitter
- Panic speed boost when ball is dangerously close

### Menus & UI
- Animated main menu with sub-screens for difficulty, settings, controls, and credits
- Rounded buttons with hover glow animations
- Smooth fade transitions between screens
- Pause / Resume / Restart mid-game
- Win / Lose end screen with Play Again option

### Settings (persisted to JSON)
- Sound ON/OFF
- Music ON/OFF
- Fullscreen / Windowed toggle
- Adjustable FPS (30 / 60 / 120 / 144 / 240)
- Adjustable winning score (3 / 5 / 7 / 10 / 15 / 21)

### Statistics (persisted to JSON)
- Current score
- Match timer
- FPS counter
- High score
- Total wins & total matches played

### Visual Effects
- Neon glow on paddles, ball, and UI elements
- Ball trail effect
- Particle explosion on scoring
- Screen shake on score
- Animated floating-dot background
- Smooth countdown animation

### Audio
- All sounds **procedurally generated** — no external audio files needed
- Paddle hit, wall bounce, score, victory, and menu click sounds
- Background ambient beat loop
- Sound / music toggles respected throughout

---

## Installation

### Prerequisites
- Python 3.10 or later
- pip

### Steps

```bash
# Clone the repository
git clone https://github.com/yourusername/pong-neon.git
cd pong-neon

# Create a virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate   # Linux / macOS
venv\Scripts\activate      # Windows

# Install dependencies
pip install -r requirements.txt

# Run the game
python main.py
```

---

## Controls

| Action | Player 1 | Player 2 |
|---|---|---|
| Move Up | `W` | `↑` |
| Move Down | `S` | `↓` |
| Pause | `P` | `P` |
| Restart | `R` | `R` |
| Back / Menu | `ESC` | `ESC` |

---

## Project Structure

```
pong-neon/
├── main.py              # Entry point — window, main loop, event routing
├── game.py              # Core gameplay: paddles, ball, scoring, effects
├── paddle.py            # Paddle entity with physics and glow rendering
├── ball.py              # Ball entity with trail and collision physics
├── ai.py                # AI controller (Easy / Medium / Hard)
├── menu.py              # All menu screens and UI components
├── settings.py          # Constants, persistent settings, and stats
├── sounds.py            # Procedural audio generation and playback
├── utils.py             # Helpers: drawing, particles, shake, timers, JSON I/O
├── requirements.txt     # Python dependencies
├── README.md
├── data/                # Auto-created: settings.json, stats.json
└── assets/
    ├── images/          # (reserved for future assets)
    ├── sounds/          # (reserved for future assets)
    └── fonts/           # (drop TTF fonts here)
```

---

## Screenshots

> *Screenshots will be added after first playthrough.*

<!-- ![Main Menu](assets/images/menu.png) -->
<!-- ![Gameplay](assets/images/gameplay.png) -->
<!-- ![Settings](assets/images/settings.png) -->

---

## Technologies Used

| Technology | Purpose |
|---|---|
| **Python 3.10+** | Core language |
| **Pygame 2.5+** | Game framework (rendering, input, audio) |
| **JSON** | Persistent settings & statistics storage |
| **Procedural Generation** | All sound effects and music synthesised at runtime |

---

## Architecture Notes

- **OOP throughout** — each game entity (Paddle, Ball, AI) is a self-contained class
- **FPS-independent movement** via delta-time (`dt`) passed every frame
- **Smooth paddle acceleration** instead of instant teleportation
- **Circle-vs-AABB collision** for accurate paddle-ball physics
- **Decoupled rendering** — game renders to an internal surface, then scales to the window, enabling resolution-independent fullscreen
- **Graceful degradation** — missing fonts or audio hardware won't crash the game

---

## Future Improvements

- [ ] Online multiplayer via WebSocket / relay server
- [ ] Power-ups (wide paddle, multi-ball, speed boost)
- [ ] Particle-based ball trail with motion blur
- [ ] Custom paddle / ball skins
- [ ] Replay system (record & playback matches)
- [ ] Leaderboard with local database
- [ ] Mobile / touchscreen support
- [ ] Networked AI training with reinforcement learning
- [ ] Configurable key bindings
- [ ] Accessibility options (colourblind mode, high-contrast UI)

---

## License

This project is open source under the **MIT License**.

---

## Acknowledgements

- Original **Pong** by Atari (1972)
- Inspired by modern neon / synthwave game aesthetics
- Built as a portfolio-quality demonstration of Python game development
=======
# Pong_game
A modern Pong game built with Python and Pygame featuring single-player AI, multiplayer mode, smooth animations, particle effects, sound, customizable settings, score tracking, and a polished UI. Designed as a portfolio-ready desktop game project.
>>>>>>> 142f5aef5cf1b3041564fb544edb297f62be2f01
