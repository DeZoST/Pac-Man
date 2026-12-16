"""Ghost AI: personalities, target selection and decision making."""

from __future__ import annotations

import random
from collections import deque

from ..entities import Ghost, GhostState
from ..entities.entities import _can_move
from ..maze import MazeMap


def manhattan(
    first_tile: tuple[int, int], second_tile: tuple[int, int]
) -> int:
    """Return the Manhattan distance between two tiles."""
    return (
        abs(first_tile[0] - second_tile[0])
        + abs(first_tile[1] - second_tile[1])
    )


BLINKY = "blinky"
PINKY = "pinky"
INKY = "inky"
CLYDE = "clyde"

PERSONALITIES = (BLINKY, PINKY, INKY, CLYDE)


def target_tile(
    ghost: Ghost,
    player_tile: tuple[int, int],
    player_direction: tuple[int, int],
    blinky_tile: tuple[int, int],
) -> tuple[int, int]:
    """Compute the target tile for a ghost according to its personality."""
    if ghost.state == GhostState.FRIGHTENED:
        return ghost.scatter_target
    if ghost.state == GhostState.EATEN:
        return ghost.home
    return player_tile


def choose_direction(
    ghost: Ghost,
    maze: MazeMap,
    target: tuple[int, int],
) -> tuple[int, int]:
    """Pick the next direction at a tile centre."""
    current_x, current_y = ghost.tile()
    valid_directions: list[tuple[int, int]] = []
    for candidate_direction in (
        (0, -1), (-1, 0), (0, 1), (1, 0)
    ):
        if _can_move(maze, current_x, current_y, candidate_direction):
            valid_directions.append(candidate_direction)

    if not valid_directions:
        for candidate_direction in (
            (0, -1), (-1, 0), (0, 1), (1, 0)
        ):
            if _can_move(maze, current_x, current_y, candidate_direction):
                valid_directions.append(candidate_direction)
        if not valid_directions:
            return (0, 0)

    if ghost.state == GhostState.FRIGHTENED:
        return random.choice(valid_directions)

    if (current_x, current_y) == target:
        return (0, 0)

    came_from: dict[
        tuple[int, int], tuple[tuple[int, int], tuple[int, int]] | None
    ] = {(current_x, current_y): None}
    queue: deque[tuple[int, int]] = deque([(current_x, current_y)])
    found = False
    while queue:
        cell_x, cell_y = queue.popleft()
        if (cell_x, cell_y) == target:
            found = True
            break
        for direction in (
            (0, -1), (-1, 0), (0, 1), (1, 0)
        ):
            next_x = cell_x + direction[0]
            next_y = cell_y + direction[1]
            if not _can_move(maze, cell_x, cell_y, direction):
                continue
            if (next_x, next_y) in came_from:
                continue
            came_from[(next_x, next_y)] = (
                (cell_x, cell_y), direction
            )
            queue.append((next_x, next_y))

    if not found or target not in came_from:
        best_direction = None
        best_score = None
        for candidate_direction in valid_directions:
            next_x = current_x + candidate_direction[0]
            next_y = current_y + candidate_direction[1]
            score = abs(next_x - target[0]) + abs(next_y - target[1])
            if best_score is None or score < best_score:
                best_score = score
                best_direction = candidate_direction
        return best_direction if best_direction is not None else (0, 0)

    cell = target
    first_direction: tuple[int, int] = (0, 0)
    entry = came_from.get(cell)
    while entry is not None and entry[0] != (current_x, current_y):
        cell = entry[0]
        entry = came_from.get(cell)
    if entry is not None:
        first_direction = entry[1]
    return first_direction


def update_ghost(
    ghost: Ghost,
    dt: float,
    maze: MazeMap,
    player_tile: tuple[int, int],
    player_direction: tuple[int, int],
    blinky_tile: tuple[int, int],
    frightened: bool,
) -> None:
    """Update a single ghost: timers, state transitions and movement."""
    if ghost.state == GhostState.FRIGHTENED:
        ghost.frightened_timer -= dt
        if ghost.frightened_timer <= 0:
            ghost.frightened_timer = 0.0
            ghost.state = GhostState.CHASE
    if ghost.state == GhostState.HOME:
        ghost.home_timer -= dt
        if ghost.home_timer <= 0:
            ghost.home_timer = 0.0
            ghost.state = GhostState.CHASE
            ghost.x, ghost.y = (
                float(ghost.home[0]), float(ghost.home[1])
            )

    if frightened and ghost.state in (
        GhostState.CHASE, GhostState.SCATTER
    ):
        ghost.state = GhostState.FRIGHTENED
        ghost.frightened_timer = max(
            ghost.frightened_timer, 8.0
        )

    if ghost.state == GhostState.EATEN:
        if ghost.tile() == ghost.home:
            ghost.state = GhostState.HOME
            ghost.home_timer = 3.0
            ghost.direction = (0, 0)
            ghost.requested = (0, 0)

    if ghost.state == GhostState.HOME:
        ghost.requested = (0, 0)
    else:
        ghost_target = target_tile(
            ghost, player_tile, player_direction, blinky_tile
        )
        ghost.requested = choose_direction(
            ghost, maze, ghost_target
        )

    ghost.update_movement(dt, maze)
