"""Search Kaggle for small VLMs that can serve as the GGA policy model.

Writes reports/models.json and reports/models.md, ranked by votes, so the
notebook's model ladder can be pointed at a model that actually exists and
plans to attach it (model_sources in kernel-metadata.json).
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kgcfg as K

QUERIES = [
    "LiquidAI/LFM2.5-VL-1.6B", "lfm2.5-vl", "lfm2-vl",
    "Qwen3-VL-4B", "Qwen3-VL-2B", "qwen3-vl-4b-instruct",
    "Qwen2.5-VL-3B", "Qwen2.5-VL-7B", "gemma-3-4b-it", "Gemma-3-4b",
    "SmolVLM", "InternVL3-2B", "MiniCPM-V", "moondream2",
    "Qwen3-VL-8B-Instruct", "qwen3-vl", "GGUF Qwen2.5-VL",
]

def search(q: str, page_size: int = 12) -> list[dict]:
    for path in ("/models/list",):
        r = K.call("GET", path, params={"search": q, "pageSize": page_size, "sortBy": "voteCount"})
        if r.status_code != 200:
            print(q, r.status_code, r.text[:200])
            continue
        try:
            data = r.json()
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("models", [])
        out = []
        for m in items:
            out.append({
                "ref": m.get("ref") or f"{m.get('ownerSlug')}/{m.get('slug')}",
                "title": m.get("title"),
                "votes": m.get("voteCount") or m.get("totalVotes"),
                "framework": m.get("framework") or m.get("frameworkName"),
                "size": m.get("totalBytes") or m.get("size"),
                "instances": [i.get("ref") if isinstance(i, dict) else i for i in (m.get("instances") or [])][:4],
            })
        return out
    return []


def main() -> int:
    rep = {}
    for q in QUERIES:
        rep[q] = search(q)
        print(q, len(rep[q]), flush=True)
    Path(K.ROOT / "reports").mkdir(exist_ok=True)
    (K.ROOT / "reports" / "models.json").write_text(json.dumps(rep, indent=1, default=str))
    seen, lines = set(), ["# Candidate vision models on Kaggle\n"]
    for q, items in rep.items():
        for m in items:
            if not m["ref"] or m["ref"] in seen:
                continue
            seen.add(m["ref"])
            lines.append(f"- `{m['ref']}` — {m['title']} · votes {m['votes']} · {m['framework']} · "
                         f"{round((m['size'] or 0)/1e9,2)} GB · {m['instances']}")
    (K.ROOT / "reports" / "models.md").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
