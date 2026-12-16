# Pygame interface

Run `make run` from the project root. For a different configuration, run
`python3 pac-man.py path/to/config.json`. The [controls table](README.md#controls)
lists the menu, movement and testing keys.

## From a key press to a frame

1. [pac-man.py](pac-man.py) creates the game. In [screen_controller.py](src/game_engine/rendering/screen_controller.py),
   `run_game()` initializes the display and fonts, opens an 800 × 800 window
   and creates an `Interface` and a `View`. It calls `pygame.quit()` on exit.
2. `Interface.run()` targets 60 frames per second. It converts milliseconds
   to seconds and caps each time step at 0.1 seconds to limit jumps after a stall.
3. `keydown()` routes each key according to the current page and game state.
   For example, Right sets `InputState.direction` to `(1, 0)`. The engine
   decides when the player can turn.
4. On the **Jeu** page, the interface calls `Game.update(dt, inputs)` and
   resets the input object. The engine handles movement, collisions, timers,
   scoring and level changes.
5. `draw()` reads `Game.snapshot()`. [game_graphics.py](src/game_engine/rendering/game_graphics.py)
   draws the maze and actors using their current positions. The player
   image follows `player_dir`, so a requested turn only appears when the
   player actually changes direction. `pygame.display.flip()` presents the frame.

## Pages and game states

The interface owns the current page and selected menu item. The engine
owns the game state. Returning to the main menu stops updates, and choosing
**Jouer** starts a fresh game.

| Page or state | What the player sees and can do |
| --- | --- |
| Menu | Start, view the top ten, read the controls or quit. The best score appears below the menu when available. |
| Meilleurs scores / Commandes | Read the leaderboard or instructions. Enter or Escape returns to the menu. |
| PLAYING | Move through the maze. The HUD shows score, lives, level and time in minutes and seconds. |
| PAUSED | Resume with Escape or choose **Reprendre** or **Retour au menu**. |
| LEVEL_COMPLETE | A banner appears while the engine waits 1.5 seconds before advancing. |
| GAME_OVER / VICTORY | Read the final score and submit a qualifying name or return to the menu. |

On the end screen, `Interface.finish()` accepts up to ten ASCII letters,
digits or spaces. Backspace removes the last character. Enter calls
`Game.finalize_highscore()` for a qualifying score. An invalid name keeps
the input open. An accepted name triggers `highscore.save()`. Escape skips
saving. The leaderboard reads `snapshot().highscores`.

## How the maze fits the window

`View.play()` computes the largest square tile that fits the board area.

```python
tile = min(752 // maze.width, 656 // maze.height)
ox = (SIZE - tile * maze.width) // 2
oy = 416 - tile * maze.height // 2
```

With the supplied configuration, tiles shrink from 43 pixels at level 1
to 18 at level 10. The offsets center the grid between the HUD and the
status line. Adding half a tile to each grid coordinate centers an actor
in its cell. Fractional coordinates allow movement between cells.

`View.walls()` reads the north, east, south and west bits of each cell.
It fills isolated cells and draws wall segments onto a reusable board
surface. A new maze replaces this surface's contents. Each frame starts
with the cached board, then adds dots, bananas, ghosts, the player and
the HUD. This removes old actor positions without redrawing every wall.

## Sprites and visual cues

`View.__init__()` loads the nine [PNG files](assets/README.md) with
transparency. `View.sprite()` preserves the aspect ratio and caches each
resized image by name and size. Nearest-neighbor scaling keeps the ghost
pixels sharp. Smooth scaling is used for the player and banana.

- The player faces right at level start and keeps the last direction when stationary.
- White dots represent regular pacgums. A banana represents a super-pacgum.
- A frightened ghost uses the blue sprite inside a turquoise ring.
  The normal blue ghost has no ring.
- An eaten ghost appears as two eyes drawn with circles while it returns home.

## Checks and troubleshooting

See the [interface checks](project_management/notes.md#pygame-checks).
If startup reports **Image inaccessible**, check the exact path and case
of the filename in the asset inventory. The loader resolves paths from
the location of `game_graphics.py`. Preserve the directory layout when distributing
the game.
