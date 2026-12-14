"""Adapter between the external A-Maze-ing generator and the game."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from mazegenerator import MazeGenerator

from ..config import ISOLATED, WALL_E, WALL_N, WALL_S, WALL_W

DIRECTIONS: dict[str, tuple[int, int]] = {
    "N": (0, -1),
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0),
}


@dataclass
class MazeMap:
    """Playable representation of a generated maze."""

    width: int
    height: int
    walls: list[list[int]]
    player_spawn: tuple[int, int]
    ghost_spawns: list[tuple[int, int]]
    super_pacgums: set[tuple[int, int]] = field(default_factory=set)
    pacgums: set[tuple[int, int]] = field(default_factory=set)

    def is_walkable(self, x: int, y: int) -> bool:
        """Return True if (x, y) is inside the maze and walkable."""
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return False
        return self.walls[y][x] != ISOLATED

    def has_wall(self, x: int, y: int, direction: str) -> bool:
        """Return True if a wall blocks movement in direction."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return True
        wall_bit = {
            "N": WALL_N, "E": WALL_E, "S": WALL_S, "W": WALL_W
        }[direction]
        return bool(self.walls[y][x] & wall_bit)

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        """Return walkable neighbours of (x, y)."""
        result: list[tuple[int, int]] = []
        for direction_name, (delta_x, delta_y) in DIRECTIONS.items():
            next_x, next_y = x + delta_x, y + delta_y
            if (
                self.is_walkable(next_x, next_y)
                and not self.has_wall(x, y, direction_name)
            ):
                result.append((next_x, next_y))
        return result

    def walkable_cells(self) -> list[tuple[int, int]]:
        """Return all walkable cells in the maze."""
        cells: list[tuple[int, int]] = []
        for y in range(self.height):
            for x in range(self.width):
                if self.is_walkable(x, y):
                    cells.append((x, y))
        return cells


class MazeAdapter:
    """Builds a MazeMap from the external generator."""

    def __init__(
        self,
        generator_factory: Callable[..., MazeGenerator] = MazeGenerator,
    ) -> None:
        """Store the generator factory used to build mazes."""
        self._generator_factory = generator_factory

    def generate(
        self,
        width: int,
        height: int,
        seed: int | None = None,
        perfect: bool = False,
        entry_cell: tuple[int, int] | None = None,
        exit_cell: tuple[int, int] | None = None,
    ) -> MazeMap:
        """Generate and adapt a maze map from the external generator."""
        kwargs: dict[str, object] = {
            "size": (width, height),
            "perfect": perfect,
        }
        if entry_cell is not None:
            kwargs["entry_cell"] = entry_cell
        if exit_cell is not None:
            kwargs["exit_cell"] = exit_cell
        if seed is not None and seed > 0:
            kwargs["seed"] = seed

        generator = self._generator_factory(**kwargs)
        walls = [row[:] for row in generator.maze]

        maze_map = MazeMap(
            width=width,
            height=height,
            walls=walls,
            player_spawn=(0, 0),
            ghost_spawns=[],
        )

        center = (width // 2, height // 2)
        walkable = maze_map.walkable_cells()
        if walkable:
            maze_map.player_spawn = min(
                walkable,
                key=lambda cell: (
                    (cell[0] - center[0]) ** 2
                    + (cell[1] - center[1]) ** 2
                ),
            )
        else:
            maze_map.player_spawn = (0, 0)

        corners = [
            (0, 0),
            (width - 1, 0),
            (0, height - 1),
            (width - 1, height - 1),
        ]
        for corner in corners:
            if maze_map.is_walkable(*corner):
                maze_map.super_pacgums.add(corner)
            else:
                if walkable:
                    nearest_walkable = min(
                        walkable,
                        key=lambda cell: (
                            (cell[0] - corner[0]) ** 2
                            + (cell[1] - corner[1]) ** 2
                        ),
                    )
                else:
                    nearest_walkable = corner
                maze_map.super_pacgums.add(nearest_walkable)

        for corner in corners:
            corner_x, corner_y = corner
            inward_x = 1 if corner_x == 0 else -1
            inward_y = 1 if corner_y == 0 else -1
            candidate_cells = [
                (corner_x + inward_x, corner_y),
                (corner_x, corner_y + inward_y),
                corner,
            ]
            spawn = corner
            for candidate in candidate_cells:
                if (
                    maze_map.is_walkable(*candidate)
                    and candidate not in maze_map.super_pacgums
                ):
                    spawn = candidate
                    break
            if spawn not in maze_map.ghost_spawns:
                maze_map.ghost_spawns.append(spawn)

        while len(maze_map.ghost_spawns) < 4 and walkable:
            extra_spawn = walkable[
                len(maze_map.ghost_spawns) % len(walkable)
            ]
            if extra_spawn not in maze_map.ghost_spawns:
                maze_map.ghost_spawns.append(extra_spawn)

        for cell in walkable:
            if cell not in maze_map.super_pacgums:
                maze_map.pacgums.add(cell)

        return maze_map
