#!/usr/bin/env python3
"""Build the competition candidates from the top-10 corpus.

Each candidate is a directory under ``submissions/`` holding one ``.ipynb`` and
its ``kernel-metadata.json`` (the private-notebook metadata inherited from the
public notebook, with the competition, model, dataset and kernel sources that
the stack needs offline).

    python scripts/build_candidates.py            # build all candidates
    python scripts/build_candidates.py c1 c2      # build a subset

The corpus is not re-fetched: ``top10/`` already holds every entry's notebook
and metadata (10/10, see ``top10/COMPLETENESS.md``).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT / "top10"
SUBS = ROOT / "submissions"

E1 = TOP / "01_ozertuu_gga-agent-0-429"
E2 = TOP / "02_kindasomethin_gga-0-415-thinking-coach-fast-actor-turn-mode"
E4 = TOP / "04_dosjannazirbayev_notebook47bfca4f36"

CREDIT = (
    "> Candidate built by the repository's submission pipeline from the public "
    "top-10 Code entries of the Kaggle *Generalist Gaming Agent* competition. "
    "Credits: ozertuu, kindasomethin, dosjannazirbayev, areebbb, dennis6886, "
    "lightningv08, kozykappa, dfranzen, nihilisticneuralnet, huikang.\n"
)


def load(path: Path) -> dict:
    notebooks = sorted(path.glob("*.ipynb"))
    if not notebooks:
        raise SystemExit(f"no notebook under {path}")
    return json.loads(notebooks[0].read_text()), notebooks[0]


def code_indices(nb: dict) -> list[int]:
    return [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]


def source(nb: dict, index: int) -> str:
    return "".join(nb["cells"][index]["source"])


def set_source(nb: dict, index: int, text: str) -> None:
    nb["cells"][index]["source"] = text.splitlines(keepends=True)


def find_code(nb: dict, marker: str) -> int:
    """Index of the first code cell whose source contains ``marker``."""
    for i in code_indices(nb):
        if marker in source(nb, i):
            return i
    raise SystemExit(f"marker not found: {marker!r}")


def credit(nb: dict, note: str) -> None:
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {},
                           "source": (CREDIT + "\n" + note + "\n").splitlines(keepends=True)})


def metadata(base_meta: dict, code_file: str, title: str, ref: str) -> dict:
    meta = dict(base_meta)
    for key in ("id_no", "docker_image", "keywords", "machine_shape", "title", "code_file",
                "is_private", "enable_internet", "enable_gpu"):
        meta.pop(key, None)
    meta.update({
        "id": ref,
        "title": title,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": ["gpu"],
        "dataset_sources": ["dfranzen/pennyroyal-v253"],
        "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": [
            "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
            "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
        ],
        "machine_shape": "NvidiaRtxPro6000",
    })
    return meta


def write(name: str, nb: dict, meta: dict, note_file: str) -> Path:
    out = SUBS / name
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.ipynb"):
        stale.unlink()
    code_file = f"{name}.ipynb"
    (out / code_file).write_text(json.dumps(nb, indent=1) + "\n", encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"built {out.relative_to(ROOT)}/{code_file} cells={len(nb['cells'])} note={note_file!r}")
    return out


# ---------------------------------------------------------------------------- c1
def build_c1() -> Path:
    """Entry #4 verbatim: the most changed fork (multi-genre upgrade, 0.401)."""
    nb, path = load(E4)
    meta = json.loads((E4 / "kernel-metadata.json").read_text())
    credit(nb, "- Source: `dosjannazirbayev/notebook47bfca4f36` (public 0.401) verbatim.\n")
    return write("c1-v34-multigenre", nb,
                 metadata(meta, "c1-v34-multigenre.ipynb", "GGA C1 V34 Multigenre",
                          "sonnguyen10/gga-c1-v34-multigenre"),
                 "entry #4 verbatim")


# ---------------------------------------------------------------------------- c2
def build_c2() -> Path:
    """Entry #1 core + entry #4's start-step anti-hijack and static-menu gates.

    Entry #4 documents two hidden-game failures its wrapper fixes: a Pause click
    loop on ``progress_knight`` (90 steps) and a 328-step loop on ``pulsegrid``.
    The wrapper is self-contained (it only touches the start step), so it ports
    onto entry #1's newer core without touching the agent itself.
    """
    nb, _ = load(E1)
    nb4, _ = load(E4)
    meta = json.loads((E1 / "kernel-metadata.json").read_text())

    # 1. the start-step wrapper (cell that defines the Agent in front of the model)
    marker = "class Agent(TwoTierAgent):"
    i = find_code(nb, marker)
    j = find_code(nb4, marker)
    set_source(nb, i, source(nb4, j))

    # 2. only learn an opening screen as a "menu" once it has stood still for 2 steps
    k = find_code(nb, "def _menu_state(self, obs, scene):")
    k4 = find_code(nb4, "def _menu_state(self, obs, scene):")
    old = source(nb, k)
    new = source(nb4, k4)
    if "def _menu_state(self, obs, scene):\n        fast_start = getattr" in new:
        def block(text: str, name: str) -> str:
            start = text.index(f"    def {name}(")
            nxt = text.find("\n    def ", start + 10)
            return text[start:] if nxt < 0 else text[start:nxt + 1]

        old_fn, new_fn = block(old, "_menu_state"), block(new, "_menu_state")
        assert old_fn in old and new_fn.strip()
        set_source(nb, k, old.replace(old_fn, new_fn))
        print("c2: replaced _menu_state with the static-gated version")

    # 3. serve 30 s earlier (the startup budget is the play time of game 1)
    c = find_code(nb, "SERVE_AT_S = ")
    set_source(nb, c, source(nb, c).replace("SERVE_AT_S = 13.5 * 60", "SERVE_AT_S = 13.0 * 60"))
    assert "SERVE_AT_S = 13.0 * 60" in source(nb, c)

    credit(nb, "- Source: `ozertuu/gga-agent-0-429` (public 0.429) core.\n"
               "- Ported from `dosjannazirbayev/notebook47bfca4f36`: start-step anti-hijack wrapper\n"
               "  (never probes for a menu after 10 s unless the coach calls the screen a menu, caps\n"
               "  initial/repeat tries) and a static gate before an opening screen is learned as a\n"
               "  menu; `SERVE_AT_S` 13.5 -> 13.0 min.\n")
    return write("c2-hybrid-antihijack", nb,
                 metadata(meta, "c2-hybrid-antihijack.ipynb", "GGA C2 Hybrid Antihijack",
                          "sonnguyen10/gga-c2-hybrid-antihijack"),
                 "entry #1 + anti-hijack wrapper")


# ---------------------------------------------------------------------------- c3
def build_c3() -> Path:
    """Entry #2 verbatim: the 0.415 turn-mode backbone entry #1 reports restoring."""
    nb, _ = load(E2)
    meta = json.loads((E2 / "kernel-metadata.json").read_text())
    credit(nb, "- Source: `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` (public 0.415) verbatim.\n")
    return write("c3-turnmode-0415", nb,
                 metadata(meta, "c3-turnmode-0415.ipynb", "GGA C3 Turnmode 0415",
                          "sonnguyen10/gga-c3-turnmode-0415"),
                 "entry #2 verbatim")


# ---------------------------------------------------------------------------- c4
def build_c4() -> Path:
    """Entry #1 verbatim: the highest-scoring public entry, as a control."""
    nb, _ = load(E1)
    meta = json.loads((E1 / "kernel-metadata.json").read_text())
    credit(nb, "- Source: `ozertuu/gga-agent-0-429` (public 0.429, best public Code entry) verbatim.\n")
    return write("c4-entry1-control", nb,
                 metadata(meta, "c4-entry1-control.ipynb", "GGA C4 Entry1 Control",
                          "sonnguyen10/gga-c4-entry1-control"),
                 "entry #1 verbatim")


BUILDERS = {"c1": build_c1, "c2": build_c2, "c3": build_c3, "c4": build_c4}


def main(argv: list[str]) -> int:
    wanted = argv[1:] or list(BUILDERS)
    for key in wanted:
        if key not in BUILDERS:
            raise SystemExit(f"unknown candidate {key!r}; choose from {sorted(BUILDERS)}")
        BUILDERS[key]()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
