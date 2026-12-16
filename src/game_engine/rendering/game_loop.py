"""Simple game loop helpers."""

from __future__ import annotations

import time
from typing import Callable

from ..config import STATE_GAME_OVER, STATE_VICTORY
from ..game import Game, InputState
from .renderer_protocol import Renderer


class GameLoop:
    """Drives a Game at a fixed-ish frame rate."""

    def __init__(
        self,
        game: Game,
        renderer: Renderer | None = None,
        fps: int = 60,
        input_provider: Callable[[], InputState] | None = None,
        max_seconds: float | None = None,
    ) -> None:
        self.game = game
        self.renderer = renderer
        self.fps = max(1, fps)
        self.input_provider = (
            input_provider if input_provider is not None
            else (lambda: InputState())
        )
        self.max_seconds = max_seconds

    def run(self) -> None:
        """Run the main loop until exit or time limit."""
        frame_time = 1.0 / self.fps
        elapsed_time = 0.0
        while True:
            frame_start = time.monotonic()
            inputs = self.input_provider()
            self.game.update(frame_time, inputs)
            if self.renderer is not None:
                self.renderer.render(self.game.snapshot())
            if self.renderer is not None and self.renderer.should_close():
                break
            if self.game.state.value in (
                STATE_GAME_OVER, STATE_VICTORY
            ):
                if self.max_seconds is None:
                    time.sleep(1.0)
                break
            if (
                self.max_seconds is not None
                and elapsed_time >= self.max_seconds
            ):
                break
            elapsed_time += frame_time
            sleep_time = frame_time - (
                time.monotonic() - frame_start
            )
            if sleep_time > 0:
                time.sleep(sleep_time)
