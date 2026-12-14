"""Player and ghost entities plus shared movement logic."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..config import (
    EATEN_SPEED,
    EXTRA_SPEED_DEFAULT,
    FRIGHTENED_SPEED,
    GHOST_SPEED,
    PLAYER_SPEED,
)
from ..maze import MazeMap


class GhostState(Enum):
    """Ghost behavioral states."""

    CHASE = "chase"
    SCATTER = "scatter"
    FRIGHTENED = "frightened"
    EATEN = "eaten"
    HOME = "home"


@dataclass
class Entity:
    """Base moving entity on the maze grid."""

    x: float
    y: float
    direction: tuple[int, int] = (0, 0)
    requested: tuple[int, int] = (0, 0)
    speed: float = PLAYER_SPEED

    def tile(self) -> tuple[int, int]:
        """Return the entity's current tile coordinates."""
        return int(round(self.x)), int(round(self.y))

    def update_movement(self, dt: float, maze: MazeMap) -> None:
        """Advance position by dt seconds, handling turns at tile centres."""
        remaining_time = dt
        iteration_guard = 0
        while remaining_time > 1e-9 and iteration_guard < 1000:
            iteration_guard += 1
            current_tile_x, current_tile_y = self.tile()
            is_at_tile_center = (
                abs(self.x - current_tile_x) < 1e-9
                and abs(self.y - current_tile_y) < 1e-9
            )
            if is_at_tile_center:
                can_apply_requested_direction = (
                    self.requested != (0, 0)
                    and _can_move(
                        maze, current_tile_x, current_tile_y, self.requested
                    )
                )
                if can_apply_requested_direction:
                    self.direction = self.requested
                current_direction_blocked = (
                    self.direction != (0, 0)
                    and not _can_move(
                        maze, current_tile_x, current_tile_y, self.direction
                    )
                )
                if current_direction_blocked:
                    self.direction = (0, 0)

            delta_x, delta_y = self.direction
            if delta_x == 0 and delta_y == 0:
                break

            if delta_x != 0:
                distance_to_next_tile = abs(
                    (current_tile_x + delta_x) - self.x
                )
            else:
                distance_to_next_tile = abs(
                    (current_tile_y + delta_y) - self.y
                )

            if distance_to_next_tile < 1e-9:
                if delta_x != 0:
                    self.x = float(current_tile_x + delta_x)
                else:
                    self.y = float(current_tile_y + delta_y)
                continue

            travel_distance = self.speed * remaining_time
            if travel_distance >= distance_to_next_tile - 1e-9:
                if delta_x != 0:
                    self.x = float(current_tile_x + delta_x)
                else:
                    self.y = float(current_tile_y + delta_y)
                remaining_time -= (
                    distance_to_next_tile / self.speed
                    if self.speed > 0
                    else 0.0
                )
            else:
                if delta_x != 0:
                    self.x += delta_x * travel_distance
                else:
                    self.y += delta_y * travel_distance
                remaining_time = 0.0


def _can_move(
    maze: MazeMap,
    current_x: int,
    current_y: int,
    direction: tuple[int, int],
) -> bool:
    """Return True if movement in direction is allowed from current cell."""
    delta_x, delta_y = direction
    next_x, next_y = current_x + delta_x, current_y + delta_y
    if not maze.is_walkable(next_x, next_y):
        return False
    direction_name = _dir_name(direction)
    return not maze.has_wall(current_x, current_y, direction_name)


def _dir_name(direction: tuple[int, int]) -> str:
    """Return the letter name for a direction vector."""
    delta_x, delta_y = direction
    if delta_x == 1:
        return "E"
    if delta_x == -1:
        return "W"
    if delta_y == 1:
        return "S"
    return "N"


@dataclass
class Player(Entity):
    """The player-controlled Pac-Man."""

    speed: float = PLAYER_SPEED
    invincible: bool = False
    extra_speed: float = EXTRA_SPEED_DEFAULT

    def effective_speed(self) -> float:
        """Return the player speed including cheat multiplier."""
        return self.speed * self.extra_speed

    def update_movement(
        self, dt: float, maze: MazeMap
    ) -> None:
        """Advance the player with effective speed applied."""
        saved_speed = self.speed
        self.speed = self.effective_speed()
        super().update_movement(dt, maze)
        self.speed = saved_speed


@dataclass
class Ghost(Entity):
    """An autonomous ghost."""

    personality: str = "blinky"
    state: GhostState = GhostState.CHASE
    home: tuple[int, int] = (0, 0)
    speed: float = GHOST_SPEED
    frightened_timer: float = 0.0
    home_timer: float = 0.0
    scatter_target: tuple[int, int] = (0, 0)

    def reset_for_level(
        self, spawn: tuple[int, int], home: tuple[int, int]
    ) -> None:
        """Reset the ghost for a new level at its spawn."""
        self.x, self.y = float(spawn[0]), float(spawn[1])
        self.direction = (0, 0)
        self.requested = (0, 0)
        self.home = home
        self.scatter_target = home
        self.state = GhostState.SCATTER
        self.frightened_timer = 0.0
        self.home_timer = 0.0

    def movement_speed(self) -> float:
        """Return the speed for the ghost's current state."""
        if self.state == GhostState.FRIGHTENED:
            return FRIGHTENED_SPEED
        if self.state == GhostState.EATEN:
            return EATEN_SPEED
        return self.speed

    def update_movement(
        self, dt: float, maze: MazeMap
    ) -> None:
        """Advance the ghost with state-dependent speed."""
        saved_speed = self.speed
        self.speed = self.movement_speed()
        super().update_movement(dt, maze)
        self.speed = saved_speed
