"""Unit and contract tests for risk-draw-live."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from config import DEFAULT_BRANCHES, DrawSettings
from service import DrawService
from store import JsonStateStore


class FakeClock:
    def __init__(self, start_ms: int = 1_700_000_000_000) -> None:
        self.now = start_ms

    def __call__(self) -> int:
        return self.now

    def advance(self, ms: int) -> None:
        self.now += ms


class DrawServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.clock = FakeClock()
        self.settings = DrawSettings(
            data_dir=self.root,
            state_file=self.root / "state.json",
            static_dir=Path(__file__).resolve().parent.parent,
            branches=DEFAULT_BRANCHES,
            spin_ms=4600,
        )
        self.svc = DrawService(self.settings, now_ms=self.clock)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_settings_from_env_resolves_root_static_assets(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        settings = DrawSettings.from_env(base_dir=repo_root)
        self.assertTrue((settings.static_dir / "screen.html").is_file())
        self.assertTrue((settings.static_dir / "participant.html").is_file())
        self.assertTrue((settings.static_dir / "qr_participant.png").is_file())

    def test_claim_draw_sequence_and_spin_cooldown(self) -> None:
        bad = self.svc.claim("不存在")
        self.assertFalse(bad["ok"])

        for idx, branch in enumerate(DEFAULT_BRANCHES, start=1):
            res = self.svc.claim(branch)
            self.assertTrue(res["ok"])
            self.assertEqual(res["item"]["seat"], idx)

        dup = self.svc.claim(DEFAULT_BRANCHES[0])
        self.assertFalse(dup["ok"])

        # Out-of-order draw must be rejected
        out_of_order = self.svc.draw(DEFAULT_BRANCHES[1])
        self.assertFalse(out_of_order["ok"])

        # First branch draws
        r1 = self.svc.draw(DEFAULT_BRANCHES[0], requested_rank=3)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["rank"], 3)

        # Second branch blocked during spin cooldown
        early = self.svc.draw(DEFAULT_BRANCHES[1])
        self.assertFalse(early["ok"])

        # After cooldown, remaining branches draw unique ranks
        assigned = {3}
        for branch in DEFAULT_BRANCHES[1:]:
            self.clock.advance(4700)
            res = self.svc.draw(branch)
            self.assertTrue(res["ok"])
            self.assertNotIn(res["rank"], assigned)
            assigned.add(res["rank"])
        self.assertEqual(assigned, {1, 2, 3, 4})

        # Reset clears state
        reset_res = self.svc.reset()
        self.assertTrue(reset_res["ok"])
        self.assertEqual(reset_res["state"]["claims"], [])
        self.assertIsNone(reset_res["state"]["spin"])

    def test_corrupt_state_file_is_backed_up_before_recovery(self) -> None:
        self.settings.state_file.write_text("{corrupt json", encoding="utf-8")
        store = JsonStateStore(
            self.settings.state_file,
            lambda: {"claims": [], "spin": None, "version": 2, "updated": 1},
        )
        loaded = store.load()
        self.assertEqual(loaded["claims"], [])
        backups = list(self.root.glob("state.json.corrupt.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "{corrupt json")
        # Recovered file is valid JSON
        self.assertEqual(json.loads(self.settings.state_file.read_text(encoding="utf-8"))["claims"], [])


if __name__ == "__main__":
    unittest.main()
