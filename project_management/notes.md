# Project management

## Team organization

- alede-ba: core game engine, algorithms, maze integration, scoring, highscore system, cheat mode.
- vilecali: graphical user interface (Pygame) and everything related.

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
| Pygame GUI | Pending |
| Deployment | Pending |

## Project analysis and choices

- Store highscores in JSON with validation and recovery from corruption.

## Risk analysis and mitigation

- Missing or invalid config: clamp values to defaults and log warnings.
- Missing or corrupt highscore file: start empty and recreate on save.

## Acceptance test plan

Manual checks performed:

- `make install` completes.
- `make run` starts and prints a final score.
- `make lint` reports no issues.
- Config errors are reported without a traceback.
- Highscore file is created and reloaded after a run.
