# GUI Documentation

## Scope

The GUI is under `src/game_engine/rendering/`. It uses Pygame (pygame-ce). It owns the window, events, screens, drawing, and name entry. It reads engine state via `Game.snapshot()`.

## Entry and window (`screen_controller.py`)

### `run_game(game)`

1. Init display and fonts.
2. Create window: `pygame.display.set_mode((SIZE, SIZE))`, caption "Pac-Man".
3. Run `Interface(game, View(screen)).run()`.
4. On pygame.error: raise RuntimeError.
5. Finally: `pygame.quit()`.

### `Interface`

Holds game, view, current page, selected menu index, name text, running flag, inputs.

- `open_page(page)`: change page, reset selection and inputs/name.
- `navigate(key, paused)`: handle Up/Down/Enter/Space/Escape in menus.
- `finish(event)`: handle name entry on game over/victory.
- `keydown(event)`: route key by page and game state.
- `draw()`: render current page.
- `run()`: main loop with pygame clock, 60 FPS cap, dt clamped to 0.1s.

### Pages

- "Menu": main menu.
- "Jeu": game screen.
- "Meilleurs scores": leaderboard.
- "Commandes": controls.

Menu options: Jouer, Meilleurs scores, Commandes, Quitter. Pause options: Reprendre, Retour au menu.

### Key handling (`keydown`)

- Menu: navigate.
- Other pages (not Jeu): Enter or Escape returns to Menu.
- Jeu + PAUSED: navigate pause menu.
- Jeu + GAME_OVER/VICTORY: finish (name entry).
- Jeu + PLAYING: movement keys, Escape pause, cheat keys.

Movement keys: arrows, WASD, ZQSD (mapped in DIRECTIONS).

Cheat keys: I, F, L, K, +, -.

### Name entry (`finish`)

- Escape: back to Menu.
- Enter: if score in top 10, finalize and save; then Menu.
- Backspace: delete char.
- Other: append ascii alnum/space, max 10 chars.

## Drawing (`game_graphics.py`)

### Constants

Colors: BACKGROUND, PANEL, TEXT, ACCENT, GOLD, MUTED, WALL. `SIZE = 800`. Asset paths. `FACING` maps directions to sprite names. `GHOSTS` maps personality to color file.

### `View`

- `__init__(screen)`: load PNG sprites into `images`, init caches.
- `sprite(key, pos, size)`: cached scaled sprite, blit centered.
- `text(label, y, size, color, x)`: cached font, render centered.
- `menu(title, options, selected, top)`: title + option buttons + hint.
- `walls(maze, tile, ox, oy)`: draw maze walls into `board` surface; cache by maze.
- `ghost(pos, size, name, state)`: draw eaten eyes, frightened ring, or sprite.
- `play(snap, status)`: draw maze, items, ghosts, player, HUD, status.

### Caching

- Sprites: `scaled` dict keyed by (key, size).
- Fonts: `fonts` dict keyed by size.
- Maze walls: `board` surface and `maze` reference; redraw only when maze changes.

### Play rendering details

1. Get maze from snapshot.
2. Compute tile size: min(752//width, 656//height).
3. Compute offsets to center grid.
4. If maze changed: reset facing, rebuild walls.
5. Blit board.
6. Draw pacgums as circles.
7. Draw super pacgums as banana sprites.
8. Draw ghosts with state handling.
9. Set facing from player direction; draw player sprite.
10. Draw HUD fields: SCORE, VIES, NIVEAU, TEMPS.
11. Draw status text at bottom.

### Ghost drawing (`ghost`)

- EATEN: draw two eyes.
- FRIGHTENED: turquoise ring + inky sprite.
- Otherwise: personality sprite.

### Status bar

Top text fields at y=22 (label) and y=53 (value), x=100+200*i.

## Assets

Sprites in `assets/`:

- `assets/pacman/*.png`: up/down/left/right.
- `assets/ghosts/fantome_*.png`: rouge, rose, bleu, vert.
- `assets/bananas/fruit_banana.png`.

Paths resolve relative to project root in dev, or `_MEIPASS`/executable dir in frozen build.

## Performance

- Sprites scaled once per (name, size).
- Fonts created once per size.
- Maze walls drawn once per maze change.
- dt clamped to 0.1s to avoid big jumps.

## Known issues

- Four PNG color profile warnings during loading.
- Sprite readability on real display at level 10 not yet checked.
- Interface text is in French.