# GUI Integration

The engine never imports Pygame, call `Game.update(dt, inputs)` and read `Game.snapshot()` every frame.

## What you build

- Pygame window, event loop, ~60 FPS.
- Keyboard -> `InputState` (arrows / WASD).
- Draw maze, dots, power pellets, player, ghosts, HUD (score, lives, level, time left).
- Screens: idle/start, paused, level complete, game over, victory.
- Cheat keys.
- Highscore name entry after game over / victory when score qualifies.
- Load config from CLI (or default), persist highscores via engine.

Engine handles maze gen, movement, collisions, scoring, ghost AI, levels, lives, timer, cheats, highscores.

## Imports

Add `src/` to `sys.path`, then:

```python
from game_engine.config import load_config, DIR_UP, DIR_DOWN, DIR_LEFT, DIR_RIGHT, DIR_NONE
from game_engine.game import Game, GameState, InputState
from game_engine.maze import MazeMap
```

## Engine API

Construct:

```python
config = load_config("config/config.json")
game = Game(config)
game.start_game()
```

Per frame:

```python
game.update(dt, inputs)
```

State: `game.state` is `GameState` enum: `IDLE, PLAYING, PAUSED, LEVEL_COMPLETE, GAME_OVER, VICTORY`.

Snapshot:

```python
snap = game.snapshot()
```

Fields: `state, score, lives, level_index, level_number, time_remaining, player_x, player_y, player_dir, ghosts, maze, pacgums, super_pacgums, highscores`. Ghosts have `x, y, personality, state`.

Pause: `game.pause()`, `game.resume()`.

Cheats: `cheat_toggle_invincible()`, `cheat_toggle_ghost_freeze()`, `cheat_add_life()`, `cheat_speed(mult)`, `skip_level()`.

Highscore:

```python
if game.state in (GameState.GAME_OVER, GameState.VICTORY):
    if game.highscore.is_top10(game.score):
        accepted = game.finalize_highscore(name)
    game.highscore.save()
```

## Maze rendering

`MazeMap`: `width, height`, `walls` (list of bitmask per cell), `is_walkable(x,y)`, `has_wall(x,y,"N"/"E"/"S"/"W")`, `player_spawn`, `ghost_spawns`, `pacgums`, `super_pacgums`.

Wall bits: `WALL_N=1, WALL_E=2, WALL_S=4, WALL_W=8, ISOLATED=15` (42 cell).

## Loop

Custom loop recommended for Pygame :

```python
clock = pygame.time.Clock()
running = True
while running:
    dt = min(clock.tick(60) / 1000.0, 0.25)
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
    keys = pygame.key.get_pressed()
    direction = (0,0)
    if keys[pygame.K_LEFT] or keys[pygame.K_a]: direction = DIR_LEFT
    # ... etc
    inputs = InputState(direction=direction, pause=pause_pressed_this_frame)
    game.update(dt, inputs)
    screen.fill((0,0,0))
    draw(game.snapshot())
    pygame.display.flip()
    if game.state in (GameState.GAME_OVER, GameState.VICTORY):
        # end screen + highscore entry, then break/restart
        ...
```

Or use provided `GameLoop` with a `Renderer` (has `render(snapshot)` + `should_close()`).

## State handling

| State               | GUI                                                                     |
| ------------------- | ----------------------------------------------------------------------- |
| IDLE                | title screen, `start_game()` on Enter/Space                             |
| PLAYING             | gameplay                                                                |
| PAUSED              | "PAUSED" overlay, keep last frame                                       |
| LEVEL_COMPLETE      | overlay engine auto-loads next level after 1.5s (don't call load_level) |
| GAME_OVER / VICTORY | end screen + highscore entry if qualifies                               |

## Highscore screen

`snapshot().highscores` gives top 10 (`.name`, `.score`). After terminal state, if `is_top10(score)`, show text input (max 10 chars), submit via `finalize_highscore(name)`, on success refresh list and `save()`.

## Config / errors

`load_config(path)` raises `FileNotFoundError` / `ValueError`, show message + exit. Invalid values clamped with warnings, no crash.

## Cheat keys (suggested)

`I` invincible, `F` freeze ghosts, `L` +life, `K` skip level, `+/-` speed. `cheat_add_life()` queued, applied on next `update` (or `update(0)`).

## Constants (from `game_engine.config`)

Directions: `DIR_UP=(0,-1), DIR_DOWN=(0,1), DIR_LEFT=(-1,0), DIR_RIGHT=(1,0), DIR_NONE=(0,0)`.

Personalities: `BLINKY, PINKY, INKY, CLYDE`.

States: `CHASE, SCATTER, FRIGHTENED, EATEN, HOME`.

Speeds: `PLAYER_SPEED=4.0, GHOST_SPEED=3.5, FRIGHTENED_SPEED=2.0, EATEN_SPEED=6.0`. `LEVEL_COMPLETE_DELAY=1.5, FRIGHTENED_DURATION=8.0`.
