# Game Engine Documentation

## Scope

The engine is everything under `src/game_engine/` except `rendering/`. It is GUI-agnostic. It does not import Pygame. It exposes `Game` with `update(dt, inputs)` and `snapshot()`.

## Package layout

- `config/`: constants, config loading and validation.
- `maze/`: adapter around the external maze generator.
- `entities/`: `Entity`, `Player`, `Ghost`, `GhostState`, movement.
- `ghosts/`: personalities, target selection, pathfinding, state updates.
- `game/`: `Game` state machine, scoring, progression, snapshots.
- `cheats/`: cheat flags.
- `highscore/`: persistent top-10 highscores.

## Configuration (`config/config.py`)

### Data classes

- `LevelConfig`: `width`, `height`.
- `GameConfig`: all game settings.

### Constants

Speeds, durations, directions, wall bits, state strings, messages. Wall bits: N=1, E=2, S=4, W=8. ISOLATED=15 marks a blocked cell (the "42" pattern).

### `load_config(path)`

1. Check file exists.
2. Read text.
3. Strip comments (`_strip_comments`).
4. Parse JSON.
5. Validate root is a dict.
6. Clamp each value with `_clamp_int`.
7. Pad levels to 10 with 15x15 if needed.
8. Return `GameConfig`.

Invalid values log a warning and use defaults. Booleans are rejected for ints.

### Comment stripping

Supports `#`, `//`, and `/* */`. Whole-line comments are skipped. Inline comments are cut at the marker.

## Maze adapter (`maze/maze_adapter.py`)

### `MazeMap`

Fields: `width`, `height`, `walls` (bitmask grid), `player_spawn`, `ghost_spawns`, `super_pacgums`, `pacgums`.

Methods:

- `is_walkable(x, y)`: in bounds and not isolated.
- `has_wall(x, y, direction)`: wall bit check. Out of bounds returns True.
- `neighbors(x, y)`: walkable neighbors with no wall between.
- `walkable_cells()`: all walkable cells.

### `MazeAdapter.generate(...)`

Builds a `MazeMap` from `MazeGenerator`. Steps:

1. Create generator with size, perfect flag, optional seed/entry/exit.
2. Copy walls.
3. Set player spawn to walkable cell nearest center.
4. Add 4 super pacgums near corners (or nearest walkable).
5. Add 4 ghost spawns near corners (inward candidate cells).
6. Pad ghost spawns to 4 if needed.
7. Add pacgums on all walkable cells except super pacgums.

`perfect=False` gives braided corridors.

## Entities (`entities/entities.py`)

### `GhostState`

Enum: CHASE, FRIGHTENED, EATEN, HOME.

### `Entity`

Base dataclass: `x`, `y`, `direction`, `requested`, `speed`.

- `tile()`: rounded grid position.
- `update_movement(dt, maze)`: moves tile by tile. At tile center, applies requested direction if possible. Reverses when blocked. Uses speed.

Movement details: it computes distance to next tile center and consumes time. It handles turns only at centers. This gives smooth movement on a grid.

### `Player`

Extends `Entity`. Has `invincible` and `extra_speed`. `effective_speed()` multiplies speed. `update_movement` swaps speed around the base call.

### `Ghost`

Extends `Entity`. Has `personality`, `state`, `home`, `speed`, timers, `scatter_target`.

- `reset_for_level(spawn, home)`: reset position and state.
- `movement_speed()`: frightened 2.0, eaten 6.0, else ghost speed.

## Ghost AI (`ghosts/ghost_ai.py`)

Constants: BLINKY, PINKY, INKY, CLYDE. `PERSONALITIES` tuple in that order.

### `target_tile(ghost, player_tile, player_direction, blinky_tile)`

Returns target based on state:

- FRIGHTENED: scatter target.
- EATEN: home.
- Otherwise: player tile.

Note: personality-based targeting (Pinky ahead, Inky vector, Clyde scatter) is not implemented. All chase the player.

### `choose_direction(ghost, maze, target)`

1. List valid directions (can move).
2. If frightened: random choice.
3. If at target: stop.
4. BFS from current tile to target. Track first direction on path.
5. If no path: pick neighbor with smallest Manhattan distance to target.

### `update_ghost(ghost, dt, maze, player_tile, player_direction, blinky_tile)`

1. Tick frightened timer; on expiry set CHASE.
2. Tick home timer; on expiry set CHASE and snap to home.
4. If EATEN and at home: set HOME, timer 3.0, stop.
5. If HOME: requested = none.
6. Else: compute target and requested direction.
7. Call `update_movement`.

## Game (`game/game.py`)

### `GameState`

Enum mapping to state strings.

### `InputState`

`direction`, `pause`.

### Snapshots

`GhostSnapshot` and `GameSnapshot` are read-only dataclasses. `GameSnapshot` includes maze, pacgums, super pacgums, highscores.

### `Game` fields

Config, adapter, highscore manager, cheats. State, score, lives, level index, time remaining. Maze, player, ghosts, pacgums, super pacgums, spawns. Timers: level complete, scatter, scatter mode, durations. Random generator.

### Key methods

- `start_game()`: reset score/lives/level, load level 0.
- `load_level(index)`: generate maze, place items, create player and 4 ghosts, set time. If index >= level count: VICTORY.
- `pause()` / `resume()`.
- `update(dt, inputs)`: main step. Handles pause toggle, terminal states, level complete timer, timeout, movement, collisions, scoring, level clear.
- `_complete_level()`: set LEVEL_COMPLETE, timer 1.5.
- `_handle_time_out()`: lose life.
- `_lose_life()`: decrement lives; if 0 -> GAME_OVER; else respawn player and ghosts, reset time.
- `skip_level()`, cheat helpers.
- `finalize_highscore(name)`: submit score.
- `snapshot()`: build read-only snapshot.

### Update flow (PLAYING)

1. Clamp dt >= 0.
2. Handle pause input.
3. If paused/terminal: return.
4. If LEVEL_COMPLETE: tick timer, load next level when done.
5. If not PLAYING: return.
6. Decrement time; on timeout lose life.
7. Set player requested direction from input.
8. Apply cheat flags (invincible, speed, level skip, extra lives).
9. Move player.
12. Compute blinky tile.
13. Move each ghost (skip if frozen).
14. Handle pacgum/super pacgum pickup and scoring; on super pacgum set ghosts to FRIGHTENED.
15. Handle ghost-player collisions.
16. If no pacgums and no super pacgums: complete level.

### Scoring

- Pacgum: `points_per_pacgum` (10).
- Super pacgum: `points_per_super_pacgum` (50).
- Ghost: `points_per_ghost` (200).

### Ghost collision

If ghost tile == player tile:

- FRIGHTENED: score ghost points, set EATEN, reverse direction.
- Otherwise (not eaten/home and not invincible): lose life.

### Cheat mode (`cheats/cheats.py`)

`CheatMode` dataclass: invincible, ghost_freeze, level_skip, extra_lives, speed_multiplier. Methods toggle/set. `reset()` on new game.

### Highscore (`highscore/highscore.py`)

`HighscoreManager`: load, save, add, is_top10, top10, entries.

- Load: validate file; skip bad entries; sort; keep top 10.
- Save: write JSON.
- Add: validate name/score; insert; sort; trim; return if kept.
- is_top10: true if fewer than 10 or score > last.

## Snapshot API

`Game.snapshot()` returns `GameSnapshot`. Fields: state, score, lives, level_index, level_number, time_remaining, player_x, player_y, player_dir, ghosts (list of GhostSnapshot), maze, pacgums, super_pacgums, highscores.

The GUI polls this each frame. It never mutates engine state.

## Testing notes

- Engine can run headless with `NullRenderer`.
- `GameLoop` in `rendering/game_loop.py` drives at fixed FPS but is unused by the main entry point.
- The main entry uses `Interface.run()` with pygame clock.