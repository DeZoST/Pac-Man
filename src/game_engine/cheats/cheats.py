"""Cheat mode flags and helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CheatMode:
    """Mutable set of cheat flags."""

    invincible: bool = False
    ghost_freeze: bool = False
    level_skip: bool = False
    extra_lives: int = 0
    speed_multiplier: float = 1.0

    def reset(self) -> None:
        """Reset all cheat flags to defaults."""
        self.invincible = False
        self.ghost_freeze = False
        self.level_skip = False
        self.extra_lives = 0
        self.speed_multiplier = 1.0

    def toggle_invincible(self) -> bool:
        """Toggle invincibility and return the new state."""
        self.invincible = not self.invincible
        return self.invincible

    def toggle_ghost_freeze(self) -> bool:
        """Toggle ghost freeze and return the new state."""
        self.ghost_freeze = not self.ghost_freeze
        return self.ghost_freeze

    def add_life(self) -> None:
        """Queue one extra life to be granted next update."""
        self.extra_lives += 1

    def set_speed(self, multiplier: float) -> None:
        """Set the player speed multiplier if positive."""
        if multiplier <= 0:
            return
        self.speed_multiplier = multiplier
