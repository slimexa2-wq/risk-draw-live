"""Thread-safe atomic JSON state persistence for risk-draw-live."""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)


class JsonStateStore:
    """Deep module encapsulating locked, atomic JSON file persistence."""

    def __init__(self, state_file: Path, default_factory: Callable[[], dict[str, Any]]) -> None:
        self._state_file = Path(state_file)
        self._default_factory = default_factory
        self._lock = threading.Lock()

    @property
    def lock(self) -> threading.Lock:
        return self._lock

    @property
    def state_file(self) -> Path:
        return self._state_file

    def load(self) -> dict[str, Any]:
        """Load state from disk, backing up corrupt payloads instead of silently dropping them."""
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        if self._state_file.is_file():
            try:
                raw = self._state_file.read_text(encoding="utf-8")
                data = json.loads(raw)
                if isinstance(data, dict) and isinstance(data.get("claims"), list):
                    return data
                logger.warning("Invalid state structure in %s; resetting after backup.", self._state_file)
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to read state file %s: %s", self._state_file, exc)
            self._backup_corrupt_file()

        state = self._default_factory()
        self.save(state)
        return state

    def save(self, state: dict[str, Any], now_ms: int | None = None) -> None:
        """Persist state atomically via temporary file + replace."""
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        state["updated"] = now_ms if now_ms is not None else int(time.time() * 1000)
        tmp = self._state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self._state_file)

    def _backup_corrupt_file(self) -> None:
        ts = int(time.time() * 1000)
        backup = self._state_file.with_name(f"{self._state_file.name}.corrupt.{ts}")
        try:
            self._state_file.replace(backup)
        except OSError as exc:
            logger.warning("Unable to back up corrupt state file %s: %s", self._state_file, exc)
