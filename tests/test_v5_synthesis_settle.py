"""v5-synthesis must keep the verified turn-settle values (0.429 delta, docs/deltas.md)."""
from __future__ import annotations

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NB = ROOT / "submissions" / "v5-synthesis" / "gga-agent-v5-synthesis.ipynb"


class V5SynthesisSettleTests(unittest.TestCase):
    def test_settle_matches_verified_0429_values(self) -> None:
        text = NB.read_text(encoding="utf-8")
        nb = json.loads(text)
        source = "\n".join(
            "".join(c.get("source", [])) if isinstance(c.get("source"), list) else c.get("source", "")
            for c in nb["cells"]
            if c.get("cell_type") == "code"
        )
        self.assertIn("TURN_SETTLE_S = 0.8", source)
        self.assertIn("TURN_SETTLE_MAX_S = 3.0", source)
        self.assertNotIn("TURN_SETTLE_S = 1.2", source)
        self.assertNotIn("TURN_SETTLE_MAX_S = 4.0", source)


if __name__ == "__main__":
    unittest.main()
