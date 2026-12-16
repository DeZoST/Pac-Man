# Project management

## Team organization

- alede-ba: core game engine, algorithms, maze integration, scoring, highscore system, cheat mode.
- vilecali: Pygame window and event loop, menus, keyboard controls, maze and sprite rendering, HUD, score entry and interface documentation.

## Timeline and progress

Work is tracked by milestones.

| Milestone | Status |
|-----------|--------|
| Configuration loading and validation | Done |
| Maze adapter around assigned package | Done |
| Player and ghost entities | Done |
| Ghost AI (personalities, states) | Done |
| Game state machine and scoring | Done |
| Highscore persistence | Done |
| Cheat mode | Done |
| Pygame GUI | Implemented and tested with a virtual display |
| Deployment | Pending |

## Project analysis and choices

- Store highscores in JSON with validation and recovery from corruption.

- Use the engine snapshot to draw each frame so the GUI and game logic share the same positions and scores.
- Cache the maze walls per level and scaled sprites by name and size to avoid repeating work every frame.

## Risk analysis and mitigation

- Missing or invalid config: clamp values to defaults and log warnings.
- Missing or corrupt highscore file: start empty and recreate on save.

- A normal blue ghost can resemble an edible ghost. A turquoise ring marks the edible state.
- Moving the executable without the PNG files breaks image loading. Include the [asset directories](../assets/README.md) when packaging.

## Acceptance test plan

Manual checks performed:

- `make install` completes.
- `make run` starts and prints a final score.
- `make lint` reports no issues.
- Config errors are reported without a traceback.
- Highscore file is created and reloaded after a run.


### Pygame checks

The following checks passed using SDL's dummy video driver. The test
used a temporary score file and simulated key presses and game states.

| Check | Result |
| --- | --- |
| Open the scores and controls pages, then start a game | Both pages rendered and the game entered `PLAYING`. |
| Press Escape and then Enter | The state changed to `PAUSED` and back to `PLAYING`. |
| Load each of the ten configured levels | All four directions and the frightened and eaten states rendered without exceptions. |
| Set level completion, victory and game over states | Each screen rendered. |
| Submit Alex with 420 points after game over | The temporary file contained the name and the main menu reopened. |

Four PNG color profile warnings appeared during loading. Before release,
check sprite readability on a real display at level 10 and repeat the
launch and score checks from the packaged build.
