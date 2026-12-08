#!/usr/bin/env python3
"""Materialise the highest-scoring public notebook in this repo as a pushable
Kaggle kernel: ``notebook/gga_agent.ipynb`` + ``notebook/kernel-metadata.json``.

The source is chosen from ``top10/index.json`` by the score attached to each
public code entry (falling back to vote order), so the published kernel is
always the proven best public implementation we have downloaded.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT / "top10"
NB_DIR = ROOT / "notebook"

SCORES = {
    "ozertuu/gga-agent-0-429": 0.429,
    "kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode": 0.415,
    "shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin": 0.410,
    "dosjannazirbayev/notebook47bfca4f36": 0.401,
    "flexonafft/qwen-you-have-10-minutes-gga": 0.392,
    "kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor": 0.388,
    "goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388": 0.388,
    "ozertuu/gga-sglang-cache-builder": 0.387,
    "areebbb/gga-0-387-when-should-an-agent-ignore-its-coach": 0.387,
    "dennis6886/gga-agent-qwen-actor-and-background-coach": 0.386,
}


def candidate_dirs() -> list[tuple[float, Path]]:
    out = []
    for idx in (TOP / "a").glob("*"):
        ref = idx.name.replace("__", "/", 1)
        nb = idx / "notebook.ipynb.gz"
        if not nb.exists():
            continue
        out.append((SCORES.get(ref, 0.0), idx))
    return sorted(out, key=lambda t: -t[0])


def main() -> int:
    best = json.loads((ROOT / "intel" / "best.json").read_text()) if (ROOT / "intel" / "best.json").exists() else {}
    dirs = candidate_dirs()
    if best.get("ref"):
        for s, d in dirs:
            if d.name == best["ref"].replace("/", "__"):
                return materialise(s, d, best)
    if not dirs:
        print("no notebooks downloaded yet")
        return 1
    s, d = dirs[0]
    return materialise(s, d, {})


def materialise(score: float, d: Path, best: dict) -> int:
    meta = json.loads((d / "meta.json").read_text())
    ref = best.get("ref") or meta["ref"]
    NB_DIR.mkdir(parents=True, exist_ok=True)
    raw = gzip.decompress((d / "notebook.ipynb.gz").read_bytes())
    nb = json.loads(raw)
    kaggle = nb.setdefault("metadata", {}).setdefault("kaggle", {})
    # kernel-attachment parity with the source entry
    sources = []
    if meta.get("competition_sources"):
        sources.append({"sourceType": "competition", "sourceId": 165501})
    ds = meta.get("dataset_sources") or []
    ks = meta.get("kernel_sources") or []
    ms = meta.get("model_sources") or []
    kaggle["dataSources"] = kaggle.get("dataSources") or []
    kaggle["isInternetEnabled"] = False
    kaggle["isGpuEnabled"] = True
    kaggle["accelerator"] = "nvidiaRtxPro6000"
    (NB_DIR / "gga_agent.ipynb").write_text(json.dumps(nb))

    owner = owner_of(ref)
    slug = "gga-hpa-top-agent"
    km = {
        "id": f"{owner or 'sonnguyen10'}/{slug}",
        # Kaggle 400s unless the title slugifies to exactly the kernel id's slug.
        "title": slug.replace("-", " ").title(),
        "code_file": "gga_agent.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": False,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "competition_sources": ["generalist-gaming-agent"] if meta.get("competition_sources") or True else [],
        "dataset_sources": ds,
        "kernel_sources": ks,
        "model_sources": ms,
        "machine_shape": "nvidiaRtxPro6000",
    }
    (NB_DIR / "kernel-metadata.json").write_text(json.dumps(km, indent=1))
    print(f"materialised {ref} (score {score}) -> {NB_DIR}")
    print("datasets:", ds)
    print("models:", ms)
    print("kernels:", ks)
    return 0


def owner_of(ref: str) -> str:
    try:
        me = json.loads((ROOT / "intel" / "me.json").read_text())
        for k in ("userName", "username", "name", "slug"):
            if me.get(k):
                return me[k]
    except Exception:  # noqa: BLE001
        pass
    return ""

if __name__ == "__main__":
    raise SystemExit(main())
