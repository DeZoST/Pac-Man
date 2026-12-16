"""Core Pac-Man game state machine."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Any

from ..cheats import CheatMode
from ..config import (
    CHASE_DURATION,
    FRIGHTENED_DURATION,
    GHOST_SPEED,
    LEVEL_COMPLETE_DELAY,
    PLAYER_SPEED,
    SCATTER_DURATION,
    STATE_GAME_OVER,
    STATE_IDLE,
    STATE_LEVEL_COMPLETE,
    STATE_PAUSED,
    STATE_PLAYING,
    STATE_VICTORY,
    GameConfig,
)
from ..config import DIR_NONE
from ..entities import Ghost, GhostState, Player
from ..ghosts import PERSONALITIES, update_ghost
from ..highscore import HighscoreManager
from ..maze import MazeAdapter, MazeMap


class GameState(Enum):
    """Game states."""

    IDLE = STATE_IDLE
    PLAYING = STATE_PLAYING
    PAUSED = STATE_PAUSED
    LEVEL_COMPLETE = STATE_LEVEL_COMPLETE
    GAME_OVER = STATE_GAME_OVER
    VICTORY = STATE_VICTORY


@dataclass
class InputState:
    """Player input for one frame."""

    direction: tuple[int, int] = (0, 0)
    pause: bool = False


@dataclass
class GhostSnapshot:
    """Read-only ghost state."""

    x: float
    y: float
    personality: str
    state: str


@dataclass
class GameSnapshot:
    """Read-only game state."""

    state: GameState
    score: int
    lives: int
    level_index: int
    level_number: int
    time_remaining: float
    player_x: float
    player_y: float
    player_dir: tuple[int, int]
    ghosts: list[GhostSnapshot]
    maze: MazeMap | None
    pacgums: set[tuple[int, int]]
    super_pacgums: set[tuple[int, int]]
    highscores: list[Any]


class Game:
    """Mutable game state and rules."""

    def __init__(
        self,
        config: GameConfig,
        adapter: MazeAdapter | None = None,
        highscore: HighscoreManager | None = None,
    ) -> None:
        self.config = config
        self.adapter = (
            adapter if adapter is not None else MazeAdapter()
        )
        self.highscore = (
            highscore
            if highscore is not None
            else HighscoreManager(config.highscore_filename)
        )
        self.cheats = CheatMode()

        self.state: GameState = GameState.IDLE
        self.score: int = 0
        self.lives: int = config.lives
        self.level_index: int = 0
        self.time_remaining: float = 0.0

        self.maze: MazeMap | None = None
        self.player: Player = Player(x=0.0, y=0.0)
        self.ghosts: list[Ghost] = []
        self.pacgums: set[tuple[int, int]] = set()
        self.super_pacgums: set[tuple[int, int]] = set()
        self.ghost_spawns: list[tuple[int, int]] = []

        self._level_complete_timer: float = 0.0
        self._scatter_timer: float = 0.0
        self._scatter_mode: bool = True
        self._scatter_duration: float = SCATTER_DURATION
        self._chase_duration: float = CHASE_DURATION
        self._random_generator = random.Random()

    def start_game(self) -> None:
        """Start a new game from level 0."""
        self.score = 0
        self.lives = self.config.lives
        self.level_index = 0
        self.cheats.reset()
        self.load_level(0)

    def load_level(self, index: int) -> None:
        """Load the level at the given index."""
        if index >= len(self.config.levels):
            self.state = GameState.VICTORY
            return
        level = self.config.levels[index]
        seed = (
            self.config.seed
            if index == 0
            else self._random_generator.randrange(1, 10 ** 9)
        )
        maze = self.adapter.generate(
            level.width, level.height, seed=seed, perfect=False
        )
        self.maze = maze
        self.level_index = index
        self.pacgums = set(maze.pacgums)
        self.super_pacgums = set(maze.super_pacgums)
        self.ghost_spawns = list(maze.ghost_spawns[:4])

        player_spawn_x, player_spawn_y = maze.player_spawn
        self.player = Player(
            x=float(player_spawn_x),
            y=float(player_spawn_y),
            speed=PLAYER_SPEED,
        )
        self.player.invincible = self.cheats.invincible

        self.ghosts = []
        personalities = list(PERSONALITIES)
        for ghost_index, spawn in enumerate(
            maze.ghost_spawns[:4]
        ):
            personality = personalities[
                ghost_index % len(personalities)
            ]
            corners = [
                (0, 0),
                (maze.width - 1, 0),
                (0, maze.height - 1),
                (maze.width - 1, maze.height - 1),
            ]
            walkable_corners = [
                corner for corner in corners
                if maze.is_walkable(*corner)
            ]
            candidate_homes = (
                walkable_corners if walkable_corners else maze.walkable_cells()
            )
            if not candidate_homes:
                candidate_homes = [(0, 0)]
            ghost_home = min(
                candidate_homes,
                key=lambda corner: (
                    (corner[0] - spawn[0]) ** 2
                    + (corner[1] - spawn[1]) ** 2
                ),
            )
            ghost = Ghost(
                personality=personality,
                x=float(spawn[0]),
                y=float(spawn[1]),
                speed=GHOST_SPEED
                + self._random_generator.uniform(-0.4, 0.4),
            )
            ghost.reset_for_level(spawn, ghost_home)
            ghost.scatter_target = ghost_home
            ghost.state = GhostState.CHASE
            self.ghosts.append(ghost)

        self.time_remaining = float(self.config.level_max_time)
        self._level_complete_timer = 0.0
        self._scatter_timer = self._scatter_duration
        self._scatter_mode = True
        self.state = GameState.PLAYING

    def pause(self) -> None:
        """Pause the game if playing."""
        if self.state == GameState.PLAYING:
            self.state = GameState.PAUSED

    def resume(self) -> None:
        """Resume the game if paused."""
        if self.state == GameState.PAUSED:
            self.state = GameState.PLAYING

    def update(
        self, dt: float, inputs: InputState | None = None
    ) -> None:
        """Advance the game state by dt seconds."""
        if dt < 0:
            dt = 0.0
        if inputs is None:
            inputs = InputState()

        if inputs.pause:
            if self.state == GameState.PLAYING:
                self.pause()
            elif self.state == GameState.PAUSED:
                self.resume()

        if self.state == GameState.PAUSED:
            return
        terminal_states = (
            GameState.GAME_OVER,
            GameState.VICTORY,
            GameState.IDLE,
        )
        if self.state in terminal_states:
            return

        if self.state == GameState.LEVEL_COMPLETE:
            self._level_complete_timer -= dt
            if self._level_complete_timer <= 0:
                self.load_level(self.level_index + 1)
            return

        if self.state != GameState.PLAYING:
            return

        maze = self.maze
        if maze is None:
            return

        self.time_remaining -= dt
        if self.time_remaining <= 0:
            self.time_remaining = 0.0
            self._handle_time_out()
            return

        if inputs.direction != (0, 0):
            self.player.requested = inputs.direction
        self.player.invincible = self.cheats.invincible
        self.player.extra_speed = self.cheats.speed_multiplier

        if self.cheats.level_skip:
            self.cheats.level_skip = False
            self._complete_level()
            return

        if self.cheats.extra_lives > 0:
            self.lives += self.cheats.extra_lives
            self.cheats.extra_lives = 0

        self._scatter_timer -= dt
        if self._scatter_timer <= 0:
            self._scatter_mode = not self._scatter_mode
            self._scatter_timer = (
                self._scatter_duration
                if self._scatter_mode
                else self._chase_duration
            )

        for ghost in self.ghosts:
            if ghost.state in (
                GhostState.CHASE, GhostState.SCATTER
            ):
                ghost.state = GhostState.CHASE

        self.player.update_movement(dt, maze)

        player_tile = self.player.tile()
        player_direction = self.player.direction
        blinky_tile = (
            self.ghosts[0].tile() if self.ghosts else player_tile
        )
        for ghost in self.ghosts:
            if self.cheats.ghost_freeze:
                continue
            update_ghost(
                ghost,
                dt,
                maze,
                player_tile,
                player_direction,
                blinky_tile,
                frightened=False,
            )

        if player_tile in self.pacgums:
            self.pacgums.discard(player_tile)
            self.score += self.config.points_per_pacgum
        if player_tile in self.super_pacgums:
            self.super_pacgums.discard(player_tile)
            self.score += self.config.points_per_super_pacgum
            for ghost in self.ghosts:
                if ghost.state not in (
                    GhostState.EATEN, GhostState.HOME
                ):
                    ghost.state = GhostState.FRIGHTENED
                    ghost.frightened_timer = FRIGHTENED_DURATION
                    ghost.direction = (
                        -ghost.direction[0], -ghost.direction[1]
                    )
                    ghost.requested = ghost.direction

        for ghost in self.ghosts:
            if ghost.tile() != player_tile:
                continue
            if ghost.state == GhostState.FRIGHTENED:
                self.score += self.config.points_per_ghost
                ghost.state = GhostState.EATEN
                ghost.frightened_timer = 0.0
                ghost.direction = (
                    -ghost.direction[0], -ghost.direction[1]
                )
                ghost.requested = ghost.direction
            elif (
                ghost.state
                not in (GhostState.EATEN, GhostState.HOME)
                and not self.player.invincible
            ):
                self._lose_life()
                return

        if not self.pacgums and not self.super_pacgums:
            self._complete_level()

    def _complete_level(self) -> None:
        """Mark the current level as complete."""
        self.state = GameState.LEVEL_COMPLETE
        self._level_complete_timer = LEVEL_COMPLETE_DELAY

    def _handle_time_out(self) -> None:
        """Handle running out of time on a level."""
        self._lose_life()

    def _lose_life(self) -> None:
        """Decrement lives and respawn or end the game."""
        self.lives -= 1
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
            return
        if self.maze is not None:
            player_spawn_x, player_spawn_y = self.maze.player_spawn
            self.player.x, self.player.y = (
                float(player_spawn_x), float(player_spawn_y)
            )
            self.player.direction = DIR_NONE
            self.player.requested = DIR_NONE
        self.time_remaining = float(self.config.level_max_time)
        for index, ghost in enumerate(self.ghosts):
            spawn = (
                self.ghost_spawns[index]
                if index < len(self.ghost_spawns)
                else ghost.home
            )
            ghost.reset_for_level(spawn, ghost.home)
            ghost.state = GhostState.CHASE

    def skip_level(self) -> None:
        """Request a level skip via cheat mode."""
        self.cheats.level_skip = True

    def cheat_toggle_invincible(self) -> bool:
        """Toggle invincibility cheat."""
        result = self.cheats.toggle_invincible()
        self.player.invincible = self.cheats.invincible
        return result

    def cheat_toggle_ghost_freeze(self) -> bool:
        """Toggle ghost freeze cheat."""
        return self.cheats.toggle_ghost_freeze()

    def cheat_add_life(self) -> None:
        """Grant one extra life via cheat mode."""
        self.cheats.extra_lives += 1

    def cheat_speed(self, multiplier: float) -> None:
        """Set cheat speed multiplier."""
        self.cheats.set_speed(multiplier)

    def finalize_highscore(self, name: str) -> bool:
        """Submit the current score to the highscore table."""
        return self.highscore.add(name, self.score)

    def snapshot(self) -> GameSnapshot:
        """Return a read-only snapshot of the game state."""
        ghosts = [
            GhostSnapshot(
                x=ghost.x,
                y=ghost.y,
                personality=ghost.personality,
                state=ghost.state.value,
            )
            for ghost in self.ghosts
        ]
        return GameSnapshot(
            state=self.state,
            score=self.score,
            lives=self.lives,
            level_index=self.level_index,
            level_number=self.level_index + 1,
            time_remaining=self.time_remaining,
            player_x=self.player.x,
            player_y=self.player.y,
            player_dir=self.player.direction,
            ghosts=ghosts,
            maze=self.maze,
            pacgums=set(self.pacgums),
            super_pacgums=set(self.super_pacgums),
            highscores=self.highscore.entries,
        )
