"""Drawing routines for the maze and French interface."""

import sys
from math import ceil
from pathlib import Path

import pygame

from ..config import ISOLATED, WALL_E, WALL_N, WALL_S, WALL_W
from ..game import GameSnapshot
from ..maze import MazeMap

BACKGROUND = "#101522"
PANEL = "#1c2941"
TEXT = "#eef4ff"
ACCENT = "#80e3ce"
GOLD = "#ffda69"
MUTED = "#a9bbd7"
WALL = "#608cf5"
if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        _base = Path(_meipass)
    else:
        _base = Path(sys.executable).resolve().parent
    ASSETS = _base / "assets"
else:
    ASSETS = Path(__file__).resolve().parents[3] / "assets"
FACING = {(1, 0): "right", (-1, 0): "left", (0, 1): "down", (0, -1): "up"}
GHOSTS = {"blinky": "rouge", "pinky": "rose", "inky": "bleu", "clyde": "vert"}
SIZE = 800


class View:
    """Draw on a fixed canvas with a centered, variable-size grid."""

    def __init__(self, screen: pygame.surface.Surface) -> None:
        self.screen = screen
        self.fonts: dict[int, pygame.font.Font] = {}
        self.maze: MazeMap | None = None
        self.board = pygame.Surface((SIZE, SIZE))

        paths = {key: f"pacman/{key}.png" for key in FACING.values()}
        paths.update({key: f"ghosts/fantome_{color}.png"
                      for key, color in GHOSTS.items()})
        paths["banana"] = "bananas/fruit_banana.png"
        try:
            self.images = {
                key: pygame.image.load(str(ASSETS / path)).convert_alpha()
                for key, path in paths.items()
            }
        except OSError as error:
            raise RuntimeError(f"Image inaccessible : {error}") from error
        self.scaled: dict[tuple[str, int], pygame.surface.Surface] = {}
        self.facing = "right"

    def sprite(self, key: str, pos: tuple[int, int], size: int) -> None:
        cache_key = (key, size)
        if cache_key not in self.scaled:
            image = self.images[key]
            bounds = image.get_rect().fit(pygame.Rect(0, 0, size, size))
            scale = (pygame.transform.scale if key in GHOSTS
                     else pygame.transform.smoothscale)
            self.scaled[cache_key] = scale(image, bounds.size)
        image = self.scaled[cache_key]
        self.screen.blit(image, image.get_rect(center=pos))

    def text(self, label: str, y: int, size: int = 30,
             color: str = TEXT, x: int = 400) -> None:
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        image = self.fonts[size].render(label, True, color)
        self.screen.blit(image, image.get_rect(center=(x, y)))

    def menu(self, title: str, options: tuple[str, ...],
             selected: int, top: int) -> None:
        self.text(title, top, 66, GOLD)
        for i, label in enumerate(options):
            y = top + 92 + i * 64
            active = i == selected
            self.screen.fill(ACCENT if active else PANEL,
                             (224, y - 25, 352, 50))
            self.text(label, y, 32, BACKGROUND if active else TEXT)
        self.text("Haut / Bas    ·    Entrée pour valider", 754, 25, MUTED)

    def walls(self, maze: MazeMap, tile: int, ox: int, oy: int) -> None:
        """Cache the static layer until the engine replaces the maze."""
        self.board.fill(BACKGROUND)
        w = max(2, tile // 12)
        for row, cells in enumerate(maze.walls):
            for col, bits in enumerate(cells):
                x, y = ox + col * tile, oy + row * tile
                if bits == ISOLATED:
                    self.board.fill(PANEL, (x, y, tile, tile))
                if bits & WALL_N:
                    self.board.fill(WALL, (x, y, tile + w, w))
                if bits & WALL_W:
                    self.board.fill(WALL, (x, y, w, tile + w))
                if bits & WALL_E:
                    self.board.fill(WALL, (x + tile, y, w, tile + w))
                if bits & WALL_S:
                    self.board.fill(WALL, (x, y + tile, tile + w, w))
        self.maze = maze

    def ghost(self, pos: tuple[int, int], size: int, name: str,
              state: str) -> None:
        if state == "eaten":
            x, y = pos
            for offset in (-1, 1):
                eye = (x + offset * (size // 5), y)
                pygame.draw.circle(self.screen, TEXT, eye, max(2, size // 6))
                pygame.draw.circle(self.screen, BACKGROUND, eye,
                                   max(1, size // 12))
        elif state == "frightened":
            pygame.draw.circle(self.screen, ACCENT, pos, size // 2,
                               max(1, size // 14))
            self.sprite("inky", pos, size * 3 // 4)
        else:
            self.sprite(name, pos, size)

    def play(self, snap: GameSnapshot, status: str) -> None:
        maze = snap.maze
        if maze is None:
            return
        tile = min(752 // maze.width, 656 // maze.height)
        ox = (SIZE - tile * maze.width) // 2
        oy = 416 - tile * maze.height // 2
        if maze is not self.maze:
            self.facing = "right"
            self.walls(maze, tile, ox, oy)
        self.screen.blit(self.board, (0, 0))

        def center(x: float, y: float) -> tuple[int, int]:
            return (ox + round((x + .5) * tile),
                    oy + round((y + .5) * tile))

        size = max(4, tile - 2 * max(2, tile // 12))
        for px, py in snap.pacgums:
            pygame.draw.circle(self.screen, TEXT, center(px, py),
                               max(1, tile // 15))
        for px, py in snap.super_pacgums:
            self.sprite("banana", center(px, py), size)
        for ghost in snap.ghosts:
            self.ghost(center(ghost.x, ghost.y), size,
                       ghost.personality, ghost.state)
        self.facing = FACING.get(snap.player_dir, self.facing)
        self.sprite(self.facing, center(snap.player_x, snap.player_y), size)

        minutes, seconds = divmod(ceil(snap.time_remaining), 60)
        fields = (("SCORE", str(snap.score)), ("VIES", str(snap.lives)),
                  ("NIVEAU", str(snap.level_number)),
                  ("TEMPS", f"{minutes:02}:{seconds:02}"))
        for i, (label, value) in enumerate(fields):
            self.text(label, 22, 22, ACCENT, 100 + 200 * i)
            self.text(value, 53, 36, TEXT, 100 + 200 * i)
        self.text(status, 774, 24, MUTED)
