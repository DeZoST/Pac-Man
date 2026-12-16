"""Configuration loading and validation for Pac-Man."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MIN_DIMENSION = 9
MAX_DIMENSION = 200
MIN_LIVES = 1
MAX_LIVES = 99
MIN_POINTS = 0
MAX_POINTS = 100000
MIN_TIME = 10
MAX_TIME = 3600
MAX_LEVELS = 1000
DEFAULT_LEVEL_COUNT = 10
DEFAULT_LEVEL_SIZE = 15
DEFAULT_LIVES = 3
DEFAULT_PACGUM = 42
DEFAULT_POINTS_PER_PACGUM = 10
DEFAULT_POINTS_PER_SUPER_PACGUM = 50
DEFAULT_POINTS_PER_GHOST = 200
DEFAULT_SEED = 42
DEFAULT_LEVEL_MAX_TIME = 90
DEFAULT_HIGHSCORE_FILENAME = "highscores.json"

PLAYER_SPEED = 4.0
GHOST_SPEED = 3.5
FRIGHTENED_SPEED = 2.0
EATEN_SPEED = 6.0
FRIGHTENED_DURATION = 8.0
HOME_DURATION = 3.0
SCATTER_DURATION = 7.0
CHASE_DURATION = 20.0
PINKY_AHEAD = 4
INKY_AHEAD = 2
CLYDE_SCATTER_DISTANCE = 8
LEVEL_COMPLETE_DELAY = 1.5
EXTRA_SPEED_DEFAULT = 1.0

MAX_NAME_LENGTH = 10
TOP_COUNT = 10
NAME_PATTERN = r"^[A-Za-z0-9 ]+$"

WALL_N = 1
WALL_E = 2
WALL_S = 4
WALL_W = 8
ISOLATED = 15

MSG_USAGE = "Usage: python3 pac-man.py <config.json>"
MSG_CONFIG_NOT_FOUND = "Configuration file not found: {path}"
MSG_CONFIG_UNREADABLE = "Cannot read configuration file: {exc}"
MSG_CONFIG_INVALID_JSON = "Invalid JSON in configuration file: {exc}"
MSG_CONFIG_ROOT_OBJECT = "Configuration root must be a JSON object"
MSG_LEVEL_NOT_OBJECT = "Level {index} is not an object; using defaults"
MSG_TOO_MANY_LEVELS = "Too many levels; truncating to {limit}"
MSG_LEVELS_INVALID = "Config 'levels' invalid; using default levels"
MSG_HIGHSCORE_INVALID = "Config 'highscore_filename' invalid; using default"
MSG_VALUE_INVALID = "Config '{name}' invalid ({value!r}); using {default}"
MSG_VALUE_OUT_OF_RANGE = (
    "Config '{name}' out of range ({value}); clamped to {clamped}"
)
MSG_SEED_INVALID = "Config 'seed' invalid; using default"
MSG_HIGHSCORE_LOAD_FAILED = "Could not load highscores ({exc}); starting empty"
MSG_HIGHSCORE_FORMAT_INVALID = "Highscore file format invalid; starting empty"
MSG_HIGHSCORE_SAVE_FAILED = "Could not save highscores: {exc}"
MSG_FINAL_SCORE = "Final score: {score}  state: {state}  level: {level}"

STATE_IDLE = "idle"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_LEVEL_COMPLETE = "level_complete"
STATE_GAME_OVER = "game_over"
STATE_VICTORY = "victory"

DIR_UP = (0, -1)
DIR_DOWN = (0, 1)
DIR_LEFT = (-1, 0)
DIR_RIGHT = (1, 0)
DIR_NONE = (0, 0)


@dataclass
class LevelConfig:
    """Configuration for a single level."""

    width: int = DEFAULT_LEVEL_SIZE
    height: int = DEFAULT_LEVEL_SIZE


@dataclass
class GameConfig:
    """Whole-game configuration."""

    highscore_filename: str = DEFAULT_HIGHSCORE_FILENAME
    levels: list[LevelConfig] = field(
        default_factory=lambda: [
            LevelConfig() for _ in range(DEFAULT_LEVEL_COUNT)
        ]
    )
    lives: int = DEFAULT_LIVES
    pacgum: int = DEFAULT_PACGUM
    points_per_pacgum: int = DEFAULT_POINTS_PER_PACGUM
    points_per_super_pacgum: int = DEFAULT_POINTS_PER_SUPER_PACGUM
    points_per_ghost: int = DEFAULT_POINTS_PER_GHOST
    seed: int = DEFAULT_SEED
    level_max_time: int = DEFAULT_LEVEL_MAX_TIME


def _strip_comments(text: str) -> str:
    """Remove comments from the config text."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#") or stripped.startswith("//"):
            continue
        cut = len(line)
        for marker in ("#", "//"):
            idx = line.find(marker)
            if idx != -1 and idx < cut:
                cut = idx
        lines.append(line[:cut])
    return "\n".join(lines)


def _coerce_int(value: Any) -> int | None:
    """Coerce a value to int, rejecting booleans and invalid types."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _clamp_int(
    value: Any, low: int, high: int, default: int, name: str
) -> int:
    """Clamp an integer config value to a safe range."""
    ivalue = _coerce_int(value)
    if ivalue is None:
        logger.warning(
            MSG_VALUE_INVALID.format(
                name=name, value=value, default=default
            )
        )
        return default
    if ivalue < low or ivalue > high:
        clamped = max(low, min(high, ivalue))
        logger.warning(
            MSG_VALUE_OUT_OF_RANGE.format(
                name=name, value=ivalue, clamped=clamped
            )
        )
        return clamped
    return ivalue


def _parse_level(raw: Any, index: int) -> LevelConfig:
    """Parse a single level entry from config."""
    if not isinstance(raw, dict):
        logger.warning(MSG_LEVEL_NOT_OBJECT.format(index=index))
        return LevelConfig()
    width = _clamp_int(
        raw.get("width", DEFAULT_LEVEL_SIZE),
        MIN_DIMENSION,
        MAX_DIMENSION,
        DEFAULT_LEVEL_SIZE,
        f"levels[{index}].width",
    )
    height = _clamp_int(
        raw.get("height", DEFAULT_LEVEL_SIZE),
        MIN_DIMENSION,
        MAX_DIMENSION,
        DEFAULT_LEVEL_SIZE,
        f"levels[{index}].height",
    )
    return LevelConfig(width=width, height=height)


def load_config(path: str | Path) -> GameConfig:
    """Load and validate a configuration file."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(MSG_CONFIG_NOT_FOUND.format(path=path))

    try:
        with path.open("r", encoding="utf-8") as handle:
            raw_text = handle.read()
    except OSError as exc:
        raise ValueError(MSG_CONFIG_UNREADABLE.format(exc=exc)) from exc

    cleaned = _strip_comments(raw_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(MSG_CONFIG_INVALID_JSON.format(exc=exc)) from exc

    if not isinstance(data, dict):
        raise ValueError(MSG_CONFIG_ROOT_OBJECT)

    config = GameConfig()

    if "highscore_filename" in data:
        name = data["highscore_filename"]
        if isinstance(name, str) and name.strip():
            config.highscore_filename = name.strip()
        else:
            logger.warning(MSG_HIGHSCORE_INVALID)

    if "levels" in data:
        raw_levels = data["levels"]
        if isinstance(raw_levels, list) and raw_levels:
            if len(raw_levels) > MAX_LEVELS:
                logger.warning(
                    MSG_TOO_MANY_LEVELS.format(limit=MAX_LEVELS)
                )
                raw_levels = raw_levels[:MAX_LEVELS]
            config.levels = [
                _parse_level(item, i)
                for i, item in enumerate(raw_levels)
            ]
        else:
            logger.warning(MSG_LEVELS_INVALID)

    if "lives" in data:
        config.lives = _clamp_int(
            data["lives"],
            MIN_LIVES,
            MAX_LIVES,
            DEFAULT_LIVES,
            "lives",
        )

    if "pacgum" in data:
        config.pacgum = _clamp_int(
            data["pacgum"],
            MIN_POINTS,
            MAX_POINTS,
            DEFAULT_PACGUM,
            "pacgum",
        )

    if "points_per_pacgum" in data:
        config.points_per_pacgum = _clamp_int(
            data["points_per_pacgum"],
            MIN_POINTS,
            MAX_POINTS,
            DEFAULT_POINTS_PER_PACGUM,
            "points_per_pacgum",
        )

    if "points_per_super_pacgum" in data:
        config.points_per_super_pacgum = _clamp_int(
            data["points_per_super_pacgum"],
            MIN_POINTS,
            MAX_POINTS,
            DEFAULT_POINTS_PER_SUPER_PACGUM,
            "points_per_super_pacgum",
        )

    if "points_per_ghost" in data:
        config.points_per_ghost = _clamp_int(
            data["points_per_ghost"],
            MIN_POINTS,
            MAX_POINTS,
            DEFAULT_POINTS_PER_GHOST,
            "points_per_ghost",
        )

    if "seed" in data:
        seed_value = _coerce_int(data["seed"])
        if seed_value is None:
            logger.warning(MSG_SEED_INVALID)
            config.seed = DEFAULT_SEED
        else:
            config.seed = seed_value

    if "level_max_time" in data:
        config.level_max_time = _clamp_int(
            data["level_max_time"],
            MIN_TIME,
            MAX_TIME,
            DEFAULT_LEVEL_MAX_TIME,
            "level_max_time",
        )

    missing = DEFAULT_LEVEL_COUNT - len(config.levels)
    if missing > 0:
        logger.warning(
            "Config has %d levels; adding %d default levels to reach %d",
            len(config.levels), missing, DEFAULT_LEVEL_COUNT,
        )
        config.levels.extend(LevelConfig() for _ in range(missing))

    return config


__all__ = [
    "MIN_DIMENSION",
    "MAX_DIMENSION",
    "MIN_LIVES",
    "MAX_LIVES",
    "MIN_POINTS",
    "MAX_POINTS",
    "MIN_TIME",
    "MAX_TIME",
    "MAX_LEVELS",
    "DEFAULT_LEVEL_COUNT",
    "DEFAULT_LEVEL_SIZE",
    "DEFAULT_LIVES",
    "DEFAULT_PACGUM",
    "DEFAULT_POINTS_PER_PACGUM",
    "DEFAULT_POINTS_PER_SUPER_PACGUM",
    "DEFAULT_POINTS_PER_GHOST",
    "DEFAULT_SEED",
    "DEFAULT_LEVEL_MAX_TIME",
    "DEFAULT_HIGHSCORE_FILENAME",
    "PLAYER_SPEED",
    "GHOST_SPEED",
    "FRIGHTENED_SPEED",
    "EATEN_SPEED",
    "FRIGHTENED_DURATION",
    "HOME_DURATION",
    "SCATTER_DURATION",
    "CHASE_DURATION",
    "PINKY_AHEAD",
    "INKY_AHEAD",
    "CLYDE_SCATTER_DISTANCE",
    "LEVEL_COMPLETE_DELAY",
    "EXTRA_SPEED_DEFAULT",
    "MAX_NAME_LENGTH",
    "TOP_COUNT",
    "NAME_PATTERN",
    "WALL_N",
    "WALL_E",
    "WALL_S",
    "WALL_W",
    "ISOLATED",
    "MSG_USAGE",
    "MSG_CONFIG_NOT_FOUND",
    "MSG_CONFIG_UNREADABLE",
    "MSG_CONFIG_INVALID_JSON",
    "MSG_CONFIG_ROOT_OBJECT",
    "MSG_LEVEL_NOT_OBJECT",
    "MSG_TOO_MANY_LEVELS",
    "MSG_LEVELS_INVALID",
    "MSG_HIGHSCORE_INVALID",
    "MSG_VALUE_INVALID",
    "MSG_VALUE_OUT_OF_RANGE",
    "MSG_SEED_INVALID",
    "MSG_HIGHSCORE_LOAD_FAILED",
    "MSG_HIGHSCORE_FORMAT_INVALID",
    "MSG_HIGHSCORE_SAVE_FAILED",
    "MSG_FINAL_SCORE",
    "STATE_IDLE",
    "STATE_PLAYING",
    "STATE_PAUSED",
    "STATE_LEVEL_COMPLETE",
    "STATE_GAME_OVER",
    "STATE_VICTORY",
    "DIR_UP",
    "DIR_DOWN",
    "DIR_LEFT",
    "DIR_RIGHT",
    "DIR_NONE",
    "LevelConfig",
    "GameConfig",
    "load_config",
]
