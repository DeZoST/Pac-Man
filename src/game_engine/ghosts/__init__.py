"""Ghosts package for the Pac-Man engine."""

from .ghost_ai import (
    BLINKY,
    CLYDE,
    INKY,
    PERSONALITIES,
    PINKY,
    choose_direction,
    manhattan,
    target_tile,
    update_ghost,
)

__all__ = [
    "BLINKY",
    "CLYDE",
    "INKY",
    "PERSONALITIES",
    "PINKY",
    "choose_direction",
    "manhattan",
    "target_tile",
    "update_ghost",
]
