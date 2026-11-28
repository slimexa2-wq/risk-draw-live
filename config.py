"""Configuration single source of truth for risk-draw-live."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BRANCHES: tuple[str, ...] = ("郫都", "龙泉", "宜宾", "双流")
DEFAULT_SPIN_MS = 4600
DEFAULT_DATA_DIR = Path("/data")
DEFAULT_STATE_FILENAME = "risk_draw_nov_state.json"


def _resolve_static_dir(base_dir: Path, raw_override: str | None) -> Path:
    if raw_override:
        return Path(raw_override).expanduser()
    nested = base_dir / "static" / "risk_draw"
    if nested.is_dir():
        return nested
    return base_dir


def _parse_branches(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return DEFAULT_BRANCHES
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    return items or DEFAULT_BRANCHES


def _parse_positive_int(raw: str | None, default: int) -> int:
    if not raw:
        return default
    try:
        val = int(raw)
        return val if val > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class DrawSettings:
    """Immutable runtime settings for the risk-draw service."""

    data_dir: Path
    state_file: Path
    static_dir: Path
    branches: tuple[str, ...] = DEFAULT_BRANCHES
    spin_ms: int = DEFAULT_SPIN_MS

    @classmethod
    def from_env(cls, base_dir: Path | None = None) -> DrawSettings:
        root = base_dir or Path(__file__).resolve().parent
        data_dir = Path(os.getenv("RISK_DRAW_DATA_DIR", str(DEFAULT_DATA_DIR))).expanduser()
        static_dir = _resolve_static_dir(root, os.getenv("RISK_DRAW_STATIC_DIR"))
        branches = _parse_branches(os.getenv("RISK_DRAW_BRANCHES"))
        spin_ms = _parse_positive_int(os.getenv("RISK_DRAW_SPIN_MS"), DEFAULT_SPIN_MS)
        return cls(
            data_dir=data_dir,
            state_file=data_dir / DEFAULT_STATE_FILENAME,
            static_dir=static_dir,
            branches=branches,
            spin_ms=spin_ms,
        )
