"""Entry point for Pac-Man.

Usage:
    python3 pac-man.py config.json
"""

from __future__ import annotations

import bootstrap
import logging
import sys
from pathlib import Path

from game_engine.config import (
    MSG_FINAL_SCORE, MSG_USAGE, load_config,
)
from game_engine.game import Game
from game_engine.rendering.screen_controller import run_game

_ROOT = bootstrap.ROOT
_BUNDLE = bootstrap.BUNDLE


def main(argv: list[str]) -> int:
    """Load config, run the game loop, and persist highscores."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s: %(message)s"
    )

    argv = list(argv)
    if len(argv) == 1 and getattr(sys, "frozen", False):
        argv.append("config.json")

    if len(argv) != 2:
        print(MSG_USAGE, file=sys.stderr)
        return 2

    config_path = Path(argv[1])
    if not config_path.is_file() and not config_path.is_absolute():
        candidates = [
            Path("config") / config_path.name,
            _ROOT / config_path.name,
            _BUNDLE / config_path.name,
        ]
        for alt in candidates:
            if alt.is_file():
                config_path = alt
                break
    try:
        config = load_config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    game = Game(config)
    try:
        run_game(game)
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(
        MSG_FINAL_SCORE.format(
            score=game.score, state=game.state.value,
            level=game.level_index + 1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
