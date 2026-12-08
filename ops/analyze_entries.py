#!/usr/bin/env python3
"""Comparative analysis of the collected top-scoring public notebooks.

Reads ``top10/a/*/notebook.txt`` (flattened source) and ``meta.json`` and emits:

  * ``docs/analysis.md``     human-readable comparison
  * ``analysis/features.json``  machine-readable per-entry feature vector

No competitor code is executed. Analysis is static: imports, model/data
sources, timing constants, decision-loop structure, and the techniques each
author describes.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = ROOT / "top10"
OUT_MD = ROOT / "docs" / "analysis.md"
OUT_JSON = ROOT / "analysis" / "features.json"

IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", re.M)

TECHNIQUES = {
    "coach": [r"\bcoach\b", r"thinking[_ ]coach", r"advisor"],
    "actor_fast": [r"\bactor\b", r"fast[_ ]path", r"reflex"],
    "turn_mode": [r"turn[_ ]?mode", r"turn_based", r"is_turn"],
    "sequence": [r"\bsequence\b", r"timed[_ ]program", r"scripted"],
    "ocr": [r"\bocr\b", r"easyocr", r"pytesseract", r"tesseract", r"read_text"],
    "template_matching": [r"template[_ ]match", r"cv2\.matchTemplate", r"match_template"],
    "frame_diff": [r"frame[_ ]diff", r"optical[_ ]flow", r"cv2\.absdiff", r"flow"],
    "hud_detection": [r"\bhud\b", r"health[_ ]bar", r"score[_ ]region", r"crop"],
    "gpu_llm": [r"vllm", r"sglang", r"llama_cpp", r"llama\.cpp", r"transformers"],
    "quantized": [r"4bit", r"4-bit", r"awq", r"gptq", r"compressed[-_]tensors", r"w4a16"],
    "background_thread": [r"threading\.Thread", r"ThreadPoolExecutor", r"concurrent\.futures",
                          r"multiprocessing"],
    "cache": [r"prefix[_ ]cache", r"radix", r"_cache\b", r"lru_cache", r"kv[_ ]cache"],
    "sample_games_hardcoded": [r"off_line", r"offline_", r"asteroid", r"capitalist", r"solitaire",
                               r"celeste", r"drex"],
    "grid_search_actions": [r"\bgrid\b", r"scan_screen", r"explore_grid", r"click_grid"],
    "stall_detection": [r"stall", r"no[_ ]progress", r"stuck", r"stagnat"],
    "score_reading": [r"score", r"points?", r"reward"],
    "keyboard_only": [r"press_key", r"hold_keys", r"key_down"],
    "mouse_only": [r"\bclick\b", r"mouse"],
}

TIME_CONST_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:#.*)?$")


def load_entries() -> list[dict]:
    out = []
    for meta_path in sorted((TOP / "a").glob("*/meta.json")):
        try:
            meta = json.loads(meta_path.read_text())
        except Exception:
            continue
        nb_txt = meta_path.parent / "notebook.txt"
        src = nb_txt.read_text(encoding="utf-8", errors="replace") if nb_txt.exists() else ""
        meta["_src"] = src
        meta["_dir"] = str(meta_path.parent)
        out.append(meta)
    return out


def analyse(e: dict) -> dict:
    src = e["_src"]
    low = src.lower()
    imports = sorted({m.group(1).split(".")[0] for m in IMPORT_RE.finditer(src)})
    tech = {}
    for name, pats in TECHNIQUES.items():
        hits = sum(len(re.findall(p, src, re.I)) for p in pats)
        tech[name] = hits
    f = {
        "ref": e["ref"],
        "version": e.get("version"),
        "votes": e.get("votes"),
        "code_chars": len(src),
        "n_cells": low.count("# --- cell"),
        "imports": imports,
        "tech": tech,
        "model_sources": e.get("model_sources") or [],
        "dataset_sources": e.get("dataset_sources") or [],
        "kernel_sources": e.get("kernel_sources") or [],
        "enable_gpu": e.get("enable_gpu"),
        "machine": e.get("machine"),
        "docker": (e.get("docker") or "")[:60],
        "writefile_agent": "agent.py" in low,
        "uses_inference_server": "ggainferenceserver" in low.lower(),
        "defines_class_agent": bool(re.search(r"class\s+Agent\b", src)),
        "has_step": bool(re.search(r"def\s+step\s*\(", src)),
        "has_reset": bool(re.search(r"def\s+(reset|_reset)", src)),
        "llm_calls": len(re.findall(r"chat\.completions|/v1/chat|generate\(|\.generate\b", src)),
        "sleeps": re.findall(r"time\.sleep\(([^)]*)\)", src)[:20],
        "budget_numbers": sorted({float(x) for x in re.findall(r"\b(\d{1,3}(?:\.\d+)?)\s*(?:s|sec|seconds)\b", low)
                                  if x.replace(".", "").isdigit()})[:20],
    }
    return f


def section(title: str) -> str:
    return f"\n## {title}\n\n"


def main() -> int:
    entries = load_entries()
    if not entries:
        print("no entries collected yet")
        return 1
    feats = [analyse(e) for e in entries]
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(feats, indent=1))

    md = ["# GGA top public entries — comparative analysis", "",
          f"Entries analysed: {len(feats)}", ""]

    md.append("| Notebook | Votes | chars | cells | GPU | writes agent.py | class Agent | LLM calls |")
    md.append("|---|---:|---:|---:|---|---|---|---:|")
    for f in feats:
        md.append(f"| [{f['ref']}](https://www.kaggle.com/code/{f['ref']}) | {f['votes']} | "
                  f"{f['code_chars']} | {f['n_cells']} | {f['enable_gpu']} | "
                  f"{f['writefile_agent']} | {f['defines_class_agent']} | {f['llm_calls']} |")

    md.append(section("Technique frequency"))
    md.append("Count of entries in which each technique appears (regex hits).\n")
    md.append("| Technique | entries | total hits |")
    md.append("|---|---:|---:|")
    for name in TECHNIQUES:
        present = sum(1 for f in feats if f["tech"][name] > 0)
        total = sum(f["tech"][name] for f in feats)
        md.append(f"| {name} | {present}/{len(feats)} | {total} |")

    md.append(section("Shared model / dataset sources"))
    for key in ("model_sources", "dataset_sources", "kernel_sources"):
        c = Counter()
        for f in feats:
            for s in f[key]:
                c[s] += 1
        md.append(f"**{key}**\n")
        if not c:
            md.append("_none_\n")
        for s, n in c.most_common(20):
            md.append(f"- `{s}` — {n} entries")
        md.append("")

    md.append(section("Imports across entries"))
    c = Counter()
    for f in feats:
        for i in f["imports"]:
            c[i] += 1
    md.append(", ".join(f"`{k}`×{v}" for k, v in c.most_common(40)))

    md.append(section("Per-entry detail"))
    for e, f in zip(entries, feats):
        md.append(f"\n### {e['ref']} (v{e.get('version')}, {e.get('votes')} votes)\n")
        md.append(f"- models: {f['model_sources']}")
        md.append(f"- datasets: {f['dataset_sources']}")
        md.append(f"- kernels: {f['kernel_sources']}")
        md.append(f"- machine: {f['machine']} gpu={f['enable_gpu']}")
        md.append(f"- techniques: {', '.join(k for k, v in f['tech'].items() if v)}")
        md.append(f"- sleeps: {f['sleeps'][:8]}")
        md.append(f"- time budget numbers: {f['budget_numbers'][:12]}")
        md.append(f"- source: `{f['ref']}` / `top10/a/{e['ref'].replace('/', '__')}/notebook.txt`")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md) + "\n")
    print(f"wrote {OUT_MD} ({len(md)} lines)")
    print("\n".join(md[:40]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
