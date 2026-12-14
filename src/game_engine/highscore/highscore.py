"""Persistent top-10 highscore system."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, asdict
from pathlib import Path

from ..config import (
    MAX_NAME_LENGTH,
    MSG_HIGHSCORE_FORMAT_INVALID,
    MSG_HIGHSCORE_LOAD_FAILED,
    MSG_HIGHSCORE_SAVE_FAILED,
    NAME_PATTERN,
    TOP_COUNT,
)

logger = logging.getLogger(__name__)

_NAME_PATTERN = re.compile(NAME_PATTERN)


@dataclass
class HighscoreEntry:
    """A single highscore entry."""

    name: str
    score: int


def _valid_name(name: str) -> str | None:
    """Return the cleaned name if valid, else None."""
    if not isinstance(name, str):
        return None
    cleaned_name = name.strip()
    if not cleaned_name or len(cleaned_name) > MAX_NAME_LENGTH:
        return None
    if not _NAME_PATTERN.match(cleaned_name):
        return None
    return cleaned_name


def _valid_score(score: object) -> int | None:
    """Return the score as int if valid, else None."""
    if isinstance(score, bool):
        return None
    try:
        if isinstance(score, int):
            value = score
        else:
            value = int(str(score))
    except (TypeError, ValueError):
        return None
    if value < 0:
        return None
    return value


class HighscoreManager:
    """Load, store and persist the top-10 highscores."""

    def __init__(self, filename: str = "highscores.json") -> None:
        self._path = Path(filename)
        self._entries: list[HighscoreEntry] = []
        self.load()

    @property
    def entries(self) -> list[HighscoreEntry]:
        return list(self._entries)

    def load(self) -> None:
        """Load and validate entries from disk."""
        self._entries = []
        if not self._path.exists():
            return
        try:
            with self._path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                MSG_HIGHSCORE_LOAD_FAILED.format(exc=exc)
            )
            return
        if not isinstance(data, list):
            logger.warning(MSG_HIGHSCORE_FORMAT_INVALID)
            return
        parsed: list[HighscoreEntry] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            name = _valid_name(item.get("name", ""))
            score = _valid_score(item.get("score", 0))
            if name is None or score is None:
                continue
            parsed.append(HighscoreEntry(name=name, score=score))
        parsed.sort(key=lambda entry: entry.score, reverse=True)
        self._entries = parsed[:TOP_COUNT]

    def save(self) -> None:
        """Persist the current top entries to disk."""
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("w", encoding="utf-8") as handle:
                json.dump(
                    [asdict(entry) for entry in self._entries],
                    handle,
                    indent=2,
                )
        except OSError as exc:
            logger.warning(
                MSG_HIGHSCORE_SAVE_FAILED.format(exc=exc)
            )

    def add(self, name: str, score: int) -> bool:
        """Add an entry if it qualifies for the top 10."""
        valid_name = _valid_name(name)
        valid_score = _valid_score(score)
        if valid_name is None or valid_score is None:
            return False
        self._entries.append(
            HighscoreEntry(name=valid_name, score=valid_score)
        )
        self._entries.sort(
            key=lambda entry: entry.score, reverse=True
        )
        trimmed = self._entries[:TOP_COUNT]
        added = len(trimmed) > 0 and any(
            entry.name == valid_name
            and entry.score == valid_score
            for entry in trimmed
        )
        self._entries = trimmed
        return added

    def is_top10(self, score: int) -> bool:
        """Return True if score qualifies for the top ten."""
        if len(self._entries) < TOP_COUNT:
            return True
        return score > self._entries[-1].score

    def top10(self) -> list[HighscoreEntry]:
        """Return a copy of the stored top entries."""
        return list(self._entries)
