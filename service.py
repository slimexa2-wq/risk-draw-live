"""Pure domain state machine for sequential branch order drawing."""

from __future__ import annotations

import random
import time
from typing import Any, Callable

from config import DrawSettings
from store import JsonStateStore


def _default_now_ms() -> int:
    return int(time.time() * 1000)


class DrawService:
    """Encapsulates claim, turn-ordered draw, spin lock, and reset rules."""

    def __init__(
        self,
        settings: DrawSettings,
        store: JsonStateStore | None = None,
        now_ms: Callable[[], int] = _default_now_ms,
    ) -> None:
        self._settings = settings
        self._now_ms = now_ms
        self._store = store or JsonStateStore(settings.state_file, self._default_state)
        self._rng = random.SystemRandom()

    def _default_state(self) -> dict[str, Any]:
        return {
            "claims": [],
            "spin": None,
            "version": 2,
            "updated": self._now_ms(),
        }

    def _public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        now = self._now_ms()
        spin = state.get("spin")
        pub_spin = None
        if isinstance(spin, dict):
            srv_ts = spin.get("server_ts", spin.get("time", now))
            age_ms = max(0, now - int(srv_ts))
            pub_spin = {
                "id": spin["id"],
                "branch": spin["branch"],
                "rank": spin["rank"],
                "age_ms": age_ms,
            }
        return {
            "claims": state.get("claims", []),
            "spin": pub_spin,
            "version": state.get("version", 2),
            "updated": state.get("updated", now),
        }

    def get_state(self) -> dict[str, Any]:
        with self._store.lock:
            state = self._store.load()
            return self._public_state(state)

    def claim(self, branch: str, client_id: str = "") -> dict[str, Any]:
        clean_branch = (branch or "").strip()
        with self._store.lock:
            state = self._store.load()
            if clean_branch not in self._settings.branches:
                return {"ok": False, "error": "请选择所属分公司", "state": self._public_state(state)}
            if any(x["branch"] == clean_branch for x in state["claims"]):
                return {"ok": False, "error": "该分公司已经认领", "state": self._public_state(state)}
            if len(state["claims"]) >= len(self._settings.branches):
                return {"ok": False, "error": "四家分公司均已完成认领", "state": self._public_state(state)}

            now = self._now_ms()
            uid = client_id or f"{now:x}-{self._rng.getrandbits(24):06x}"
            item = {
                "id": uid,
                "branch": clean_branch,
                "time": now,
                "seat": len(state["claims"]) + 1,
                "rank": None,
            }
            state["claims"].append(item)
            self._store.save(state, now_ms=now)
            return {"ok": True, "item": item, "state": self._public_state(state)}

    def draw(self, branch: str, requested_rank: int | None = None, spin_id: str = "") -> dict[str, Any]:
        clean_branch = (branch or "").strip()
        with self._store.lock:
            state = self._store.load()
            now = self._now_ms()
            spin = state.get("spin")
            if isinstance(spin, dict) and (now - int(spin.get("server_ts", 0)) < self._settings.spin_ms):
                return {"ok": False, "error": "上一轮正在揭晓，请稍候", "state": self._public_state(state)}

            me = next((x for x in state["claims"] if x["branch"] == clean_branch), None)
            if not me:
                return {"ok": False, "error": "请先认领抽签席位", "state": self._public_state(state)}
            if me.get("rank"):
                return {"ok": False, "error": "该分公司已经完成抽签", "state": self._public_state(state)}

            nxt = next((x for x in state["claims"] if not x.get("rank")), None)
            if not nxt or nxt["branch"] != clean_branch:
                return {"ok": False, "error": "请按照认领先后顺序依次抽签", "state": self._public_state(state)}

            taken_ranks = {x["rank"] for x in state["claims"] if x.get("rank")}
            all_ranks = range(1, len(self._settings.branches) + 1)
            available = [r for r in all_ranks if r not in taken_ranks]
            if not available:
                return {"ok": False, "error": "本场抽签已经结束", "state": self._public_state(state)}

            rank = requested_rank if requested_rank in available else self._rng.choice(available)
            me["rank"] = rank
            resolved_spin_id = spin_id or f"{now:x}-{self._rng.getrandbits(24):06x}"
            state["spin"] = {
                "id": resolved_spin_id,
                "branch": clean_branch,
                "rank": rank,
                "server_ts": now,
            }
            self._store.save(state, now_ms=now)
            return {"ok": True, "rank": rank, "state": self._public_state(state)}

    def reset(self) -> dict[str, Any]:
        with self._store.lock:
            now = self._now_ms()
            state = self._default_state()
            self._store.save(state, now_ms=now)
            return {"ok": True, "state": self._public_state(state)}
