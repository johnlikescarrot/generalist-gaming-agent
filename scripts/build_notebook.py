#!/usr/bin/env python3
"""Assemble the submission notebook from ``notebook/agent.py``.

The generated notebook is the deliverable that gets published to Kaggle:

1. markdown header (provenance, design, expected behaviour)
2. ``%%writefile /kaggle/working/agent.py`` with the agent source
3. import/self-test cell (fails loudly instead of silently scoring 0)
4. inference-server cell, guarded for local vs. rerun execution
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "notebook" / "agent.py"
NOTEBOOK = ROOT / "notebook" / "gga_agent.ipynb"

HEADER = """# Generalist Gaming Agent: exploration-first bandit policy

No model server, no network, no GPU dependency. `Agent.__init__` is instant, so
no decision is ever late for a scheduling reason; the 90 s decision budget is
never in play.

**How it plays 32 unseen games**

* **Self-supervised reward from pixels.** Every decision is credited with how
  much the screen changed (`obs.frames` / `obs.history`), so the agent learns
  *this* game's productive inputs within seconds, from raw frames only.
* **UCB bandit over generic macros** (`hold_keys`, timed `sequence`, `click`,
  `drag`, `scroll`, `wait`), pruned by the controls brief
  (`obs.info["controls"]`) so an arrow-key game never wastes decisions on drags.
* **Unstick ladder.** Static screens (menus, intros, "level complete") are
  detected by a coarse 8x8 frame-delta tracker and resolved by escalating clicks,
  Enter/Space, arrows and scrolls.
* **Curriculum within a game.** 55% of the clock is exploration, then the
  agent exploits the macro with the highest observed novelty-per-action.
* **Never raises.** All observations are read defensively and every action is
  validated against the advertised tool schemas; anything unexpected becomes
  `skip`, which keeps the previous inputs running.
"""

SERVE = '''# Serve the agent. In the competition rerun the harness drives `Agent.step`
# for all 32 games; locally this writes a placeholder submission.parquet.
import os

from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

server = GGAInferenceServer()
if os.environ.get("KAGGLE_IS_COMPETITION_RERUN"):
    server.run()
else:
    server.run_local_gateway()
'''

SELFTEST = '''# Fail fast if the agent cannot be imported or cannot answer a synthetic step.
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("gga_agent", "/kaggle/working/agent.py")
module = importlib.util.module_from_spec(spec)
sys.modules["gga_agent"] = module
spec.loader.exec_module(module)

agent = module.Agent()


class _Obs:
    info = {"width": 640, "height": 480, "description": "Collect coins.",
            "controls": "Arrow keys to move, Space to jump, click to select"}
    elapsed_s = 0.0
    remaining_s = 600.0
    image = None
    last_action = None


action = agent.step(_Obs(), [{"name": name} for name in
                            ("click", "move", "drag", "scroll", "press_key", "hold_keys",
                             "key_down", "key_up", "wait", "sequence", "skip")])
print("smoke action:", action)
assert action is not None
'''


def code_cell(src: str, cell_id: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "id": cell_id,
            "metadata": {}, "outputs": [], "source": src.splitlines(keepends=True)}


def md_cell(src: str, cell_id: str) -> dict:
    return {"cell_type": "markdown", "id": cell_id,
            "metadata": {}, "source": src.splitlines(keepends=True)}


def main() -> None:
    agent_src = AGENT.read_text(encoding="utf-8")
    if "\n%%" in agent_src:
        raise SystemExit("agent.py must not contain a cell magic line")
    cells = [
        md_cell(HEADER, "candidate-overview"),
        code_cell("%%writefile /kaggle/working/agent.py\n" + agent_src, "agent-source"),
        code_cell(SELFTEST, "agent-smoke-test"),
        code_cell(SERVE, "inference-server"),
    ]
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NOTEBOOK.write_text(json.dumps(nb, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {NOTEBOOK} ({len(cells)} cells, {len(agent_src)} chars of agent source)")


if __name__ == "__main__":
    main()
