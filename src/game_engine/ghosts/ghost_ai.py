"""Ghost AI: personalities, target selection and decision making."""

from __future__ import annotations

import random

from ..config import CLYDE_SCATTER_DISTANCE, INKY_AHEAD, PINKY_AHEAD
from ..entities import Ghost, GhostState
from ..entities.entities import _can_move
from ..maze import MazeMap

BLINKY = "blinky"
PINKY = "pinky"
INKY = "inky"
CLYDE = "clyde"

PERSONALITIES = (BLINKY, PINKY, INKY, CLYDE)


def manhattan(
    first_tile: tuple[int, int], second_tile: tuple[int, int]
) -> int:
    """Return the Manhattan distance between two tiles."""
    return (
        abs(first_tile[0] - second_tile[0])
        + abs(first_tile[1] - second_tile[1])
    )


def target_tile(
    ghost: Ghost,
    player_tile: tuple[int, int],
    player_direction: tuple[int, int],
    blinky_tile: tuple[int, int],
) -> tuple[int, int]:
    """Compute the target tile for a ghost according to its personality."""
    if ghost.state == GhostState.SCATTER:
        return ghost.scatter_target
    if ghost.state == GhostState.FRIGHTENED:
        return ghost.scatter_target
    if ghost.state == GhostState.EATEN:
        return ghost.home

    player_x, player_y = player_tile
    direction_x, direction_y = player_direction
    if ghost.personality == BLINKY:
        return player_tile
    if ghost.personality == PINKY:
        return (
            player_x + direction_x * PINKY_AHEAD,
            player_y + direction_y * PINKY_AHEAD,
        )
    if ghost.personality == INKY:
        ahead_tile = (
            player_x + direction_x * INKY_AHEAD,
            player_y + direction_y * INKY_AHEAD,
        )
        return (
            ahead_tile[0] + (ahead_tile[0] - blinky_tile[0]),
            ahead_tile[1] + (ahead_tile[1] - blinky_tile[1]),
        )
    if ghost.personality == CLYDE:
        if manhattan(ghost.tile(), player_tile) > CLYDE_SCATTER_DISTANCE:
            return player_tile
        return ghost.scatter_target
    return player_tile


def choose_direction(
    ghost: Ghost,
    maze: MazeMap,
    target: tuple[int, int],
) -> tuple[int, int]:
    """Pick the next direction at a tile centre."""
    current_x, current_y = ghost.tile()
    current_direction = ghost.direction
    reverse_direction = (
        -current_direction[0], -current_direction[1]
    )

    valid_directions: list[tuple[int, int]] = []
    for candidate_direction in (
        (1, 0), (-1, 0), (0, 1), (0, -1)
    ):
        is_reverse_not_allowed = (
            candidate_direction == reverse_direction
            and ghost.state
            not in (GhostState.EATEN, GhostState.HOME)
        )
        if is_reverse_not_allowed:
            continue
        if _can_move(maze, current_x, current_y, candidate_direction):
            valid_directions.append(candidate_direction)

    if not valid_directions:
        for candidate_direction in (
            (1, 0), (-1, 0), (0, 1), (0, -1)
        ):
            if _can_move(maze, current_x, current_y, candidate_direction):
                valid_directions.append(candidate_direction)
        if not valid_directions:
            return (0, 0)

    if ghost.state == GhostState.FRIGHTENED:
        return random.choice(valid_directions)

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

    current_x, current_y = ghost.tile()
    is_at_tile_center = (
        abs(ghost.x - current_x) < 1e-9
        and abs(ghost.y - current_y) < 1e-9
    )
    if is_at_tile_center:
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
