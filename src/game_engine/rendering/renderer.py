"""Renderer abstraction used by the GUI layer."""

from __future__ import annotations

from typing import Protocol

from ..game import GameSnapshot


class Renderer(Protocol):
    """Renderer interface."""

    def render(self, snapshot: GameSnapshot) -> None:
        """Render a snapshot."""

    def should_close(self) -> bool:
        """Return True if the renderer should close."""


class NullRenderer:
    """Renderer that does nothing; used for headless execution."""

    def __init__(self) -> None:
        self._close = False

    def render(self, snapshot: GameSnapshot) -> None:
        """Render nothing."""
        return None

    def should_close(self) -> bool:
        """Return the close flag."""
        return self._close

    def close(self) -> None:
        """Mark the renderer as closed."""
        self._close = True
