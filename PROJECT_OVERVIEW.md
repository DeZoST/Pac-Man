# Pac-Man Project Overview

## What this project is

This project is a Python reimplementation of the classic Pac-Man arcade game.
It is a 42 curriculum project made by two people: alede-ba and vilecali.
The work is split into two parts:

- The core game engine. It holds game rules, movement, AI, scoring, levels, and highscores.
- The graphical user interface (GUI). It uses Pygame to draw the maze, sprites, menus, and HUD.

The engine does not know about Pygame. It exposes a `Game` object with `update(dt, inputs)` and `snapshot()`. The GUI reads the snapshot and draws each frame. This separation makes the engine easy to test without a screen.

## Main files

- `pac-man.py`: entry point. Loads config, creates `Game`, calls `run_game(game)`.
- `bootstrap.py`: adds `src` and the mazegenerator wheel to the Python path.
- `config/config.json`: game settings.
- `src/game_engine/`: all engine code.
- `src/game_engine/rendering/`: Pygame GUI code.
- `assets/`: PNG sprites.
- `Makefile`: install, run, lint, clean, package.

## How a run works

1. `pac-man.py` reads the config file path from the command line.
2. It loads and validates the config with `load_config`.
3. It creates `Game(config)`.
4. It calls `run_game(game)`, which opens a Pygame window and runs the interface loop.
5. The interface loop reads keys, calls `game.update(dt, inputs)`, then draws `game.snapshot()`.
6. When the window closes, the final score is printed.

## Game states

The game uses a state machine. States are:

- `IDLE`: no game running.
- `PLAYING`: active game.
- `PAUSED`: game frozen.
- `LEVEL_COMPLETE`: short delay before next level.
- `GAME_OVER`: player lost all lives.
- `VICTORY`: player finished all levels.

## Core gameplay

- The player moves on a grid maze.
- White dots (pacgums) give points.
- Four bananas (super pacgums) make ghosts edible for a short time.
- Eating an edible ghost gives points and sends its eyes back home.
- A normal ghost contact or running out of time costs one life.
- Clearing all dots and bananas completes the level.
- Ten levels, growing in size.
- Time limit per level: 90 seconds by default.

## Ghosts

Four ghosts. Each has a home corner. States: chase, frightened, eaten, home. Super pacgum triggers frightened. Eaten ghosts return home, wait, then chase again.

Note: the current code makes all non-frightened ghosts chase the player directly. The personality targets are defined but the target function returns the player tile for all ghosts. This is a known simplification.

## Maze generation

Mazes come from the external `mazegenerator` package. The adapter `MazeAdapter` converts its bitmask grid into a `MazeMap`. It places:

- Player spawn near the center.
- Four super pacgums near the corners.
- Four ghost spawns near the corners.
- Pacgums on all other walkable cells.

`PERFECT` is `False` to braid the maze, so corridors have loops and the player is not trapped.

## Configuration

Config is JSON with `#`, `//`, and `/* */` comments allowed. Invalid or missing values are clamped to safe defaults and a warning is logged. Keys:

| Key                     | Default            | Meaning                 |
| ----------------------- | ------------------ | ----------------------- |
| highscore_filename      | highscores.json    | Highscore file path     |
| levels                  | 10 levels of 15x15 | Array of width/height   |
| lives                   | 3                  | Starting lives          |
| pacgum                  | 42                 | Reserved                |
| points_per_pacgum       | 10                 | Points per dot          |
| points_per_super_pacgum | 50                 | Points per banana       |
| points_per_ghost        | 200                | Points per edible ghost |
| seed                    | 42                 | Seed for level 1        |
| level_max_time          | 90                 | Seconds per level       |

## Highscore system

Top 10 scores stored as JSON array of `{name, score}`. Names: max 10 chars, alphanumeric and spaces. Scores: non-negative integers. Missing or corrupt files start empty and recreate on save.

## Cheat mode

Keys during play:

- I: toggle invincibility.
- F: freeze ghosts.
- L: add one life.
- K: skip level.
- +: double speed.
- -: normal speed.

## GUI highlights

- Fixed 800x800 canvas.
- Menus in French: Jouer, Meilleurs scores, Commandes, Quitter.
- HUD: score, lives, level, time.
- Active cheats shown below the maze.
- Name entry after game over or victory if top 10.
- Sprites cached by name and size. Maze walls cached per level.

## Build and run

```bash
make install
make run
# or
python3 pac-man.py config.json
```

Debug and lint:

```bash
make debug
make lint
```

Package for itch.io:

```bash
make package
```

## Risks and known issues

- Moving the executable without PNG files breaks image loading. Include asset directories.

## Evaluation talking points

- Clear separation between engine and GUI via snapshot API.
- Defensive config loading with clamping and logging.
- Robust highscore persistence with validation and recovery.
- Maze adapter isolates external generator from game logic.
- Movement uses tile-center turning for smooth grid movement.
- Ghost pathfinding uses BFS with a Manhattan fallback.
- Caching avoids per-frame work.
