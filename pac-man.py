"""Entry point for Pac-Man.

Usage:
    python3 pac-man.py config.json
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from game_engine.config import (  # noqa: E402
    MSG_FINAL_SCORE,
    MSG_USAGE,
    load_config,
)
from game_engine.game import Game  # noqa: E402
from game_engine.rendering import GameLoop, NullRenderer  # noqa: E402


def main(argv: list[str]) -> int:
    """Load config, run the game loop, and persist highscores."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s: %(message)s"
    )

    if len(argv) != 2:
        print(MSG_USAGE, file=sys.stderr)
        return 2

    config_path = Path(argv[1])
    if not config_path.is_file() and not config_path.is_absolute():
        alt = Path("config") / config_path.name
        if alt.is_file():
            config_path = alt
    try:
        config = load_config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    game = Game(config)
    game.start_game()

    renderer = NullRenderer()
    loop = GameLoop(game, renderer=renderer, fps=10, max_seconds=5.0)
    loop.run()

    if game.score > 0:
        game.highscore.save()

    print(
        MSG_FINAL_SCORE.format(
            score=game.score, state=game.state.value,
            level=game.level_index + 1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
