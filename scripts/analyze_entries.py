#!/usr/bin/env python3
"""Stage 3: analyse the downloaded entries and write a diff-driven report.

Produces
  research/ANALYSIS.md          human-readable: ranking, stack, knobs, per-entry deltas
  research/knobs.json           every tunable constant found in each entry
  research/deltas.json          line-level deltas of each entry against the top-1
"""
from __future__ import annotations

import difflib
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(ROOT, "research", "entries")
EXTRACTED = os.path.join(ROOT, "research", "extracted")
OUT = os.path.join(ROOT, "research")

KNOB_RE = re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*=\s*(.+?)\s*(?:#\s*(.*))?$")
V34_RE = re.compile(r"^(V\d+_[A-Z0-9_]+)\s*=\s*(True|False)")


def load_nb(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def cells_of(nb):
    return [("".join(c.get("source", "")), c.get("cell_type", "")) for c in nb.get("cells", [])]


def extract_top_level_sources(ref: str) -> dict[str, str]:
    """Extract the notebook cells into files (idempotent)."""
    safe = ref.replace("/", "__")
    src = os.path.join(ENTRIES, safe, "source")
    nbs = glob.glob(os.path.join(src, "*.ipynb"))
    if not nbs:
        return {}
    out = os.path.join(EXTRACTED, safe)
    os.makedirs(out, exist_ok=True)
    nb = load_nb(nbs[0])
    if not nb:
        return {}
    files = {}
    for i, (src_text, kind) in enumerate(cells_of(nb)):
        ext = "md" if kind == "markdown" else "py"
        p = os.path.join(out, f"{i:02d}.{ext}")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src_text)
        files[os.path.basename(p)] = src_text
    return files


def knobs(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = KNOB_RE.match(line) or V34_RE.match(line)
        if m:
            out[m.group(1)] = (m.group(2).strip(), (m.group(3) or "").strip() if m.lastindex and m.lastindex >= 3 else "")
        elif V34_RE.match(line):
            m2 = V34_RE.match(line)
            out[m2.group(1)] = (m2.group(2), "")
    return out


def main() -> None:
    with open(os.path.join(OUT, "top_entries.json"), encoding="utf-8") as f:
        entries = json.load(f)

    per_entry, all_knobs = [], {}
    for e in entries:
        ref = e["ref"]
        safe = ref.replace("/", "__")
        files = extract_top_level_sources(ref)
        biggest = ""
        total = 0
        for name, text in files.items():
            total += len(text)
            if name.endswith(".py") and len(text) > len(biggest):
                biggest = text
        k = knobs(biggest)
        all_knobs[safe] = k
        deps = []
        meta_path = os.path.join(ENTRIES, safe, "source", "kernel-metadata.json")
        meta = {}
        if os.path.isfile(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            deps = (meta.get("dataset_sources") or []) + (meta.get("model_sources") or []) + (meta.get("kernel_sources") or [])
        per_entry.append(
            {
                **e,
                "cells": len(files),
                "code_chars": total,
                "knobs": len(k),
                "deps": deps,
                "gpu": meta.get("enable_gpu"),
                "accelerator": meta.get("machine_shape"),
                "internet": meta.get("enable_internet"),
            }
        )

    # knob matrix: value per entry
    names = sorted({n for k in all_knobs.values() for n in k})
    matrix = {}
    for n in names:
        row = {}
        for i, e in enumerate(entries):
            safe = e["ref"].replace("/", "__")
            if n in all_knobs[safe]:
                row[e["ref"]] = all_knobs[safe][n][0]
        if len(row) >= 2:  # only show knobs that at least two entries define
            matrix[n] = row

    # deltas against the top entry
    base_ref = entries[0]["ref"].replace("/", "__")
    base_files = extract_top_level_sources(entries[0]["ref"])
    base_code = next((v for k, v in sorted(base_files.items()) if k.endswith(".py") and len(v) > 20000), "")
    deltas = {}
    for e in entries[1:]:
        safe = e["ref"].replace("/", "__")
        files = extract_top_level_sources(e["ref"])
        code = next((v for k, v in sorted(files.items()) if k.endswith(".py") and len(v) > 20000), "")
        if not code or not base_code:
            deltas[safe] = {"error": "no comparable agent cell"}
            continue
        a, b = base_code.splitlines(), code.splitlines()
        sm = difflib.SequenceMatcher(None, a, b)
        hunks = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            hunks.append(
                {
                    "tag": tag,
                    "base_lines": [l[:200] for l in a[i1:i2][:12]],
                    "own_lines": [l[:200] for l in b[j1:j2][:12]],
                }
            )
        deltas[safe] = {"base": base_ref, "hunks": hunks, "n_hunks": len(hunks), "same_file": len(a) == len(b)}

    with open(os.path.join(OUT, "knobs.json"), "w", encoding="utf-8") as f:
        json.dump({"entries": all_knobs, "matrix": matrix}, f, indent=2)
    with open(os.path.join(OUT, "deltas.json"), "w", encoding="utf-8") as f:
        json.dump(deltas, f, indent=2)

    # markdown report
    L = []
    L.append("# GGA entry analysis\n")
    L.append(f"Base for deltas: **{entries[0]['ref']}** ({entries[0]['title']}).\n")
    L.append("## Ranking and stack\n")
    L.append("| # | entry | votes | cells | code chars | knobs | GPU | accelerator | inputs |")
    L.append("| - | ----- | ----- | ----- | ---------- | ----- | --- | ----------- | ------ |")
    for r in per_entry:
        L.append(
            f"| {r['rank']} | [`{r['ref']}`]({r['url']}) | {r['votes']} | {r['cells']} | {r['code_chars']} | "
            f"{r['knobs']} | {r['gpu']} | {r['accelerator']} | {', '.join(d.split('/')[0] for d in r['deps'])} |"
        )
    L.append("")
    L.append("## Knobs that differ between entries\n")
    L.append("| knob | " + " | ".join(f"#{e['rank']}" for e in entries) + " |")
    L.append("| ---- | " + " | ".join("---" for _ in entries) + " |")
    for n, row in matrix.items():
        vals = [str(row.get(e["ref"], "-"))[:22] for e in entries]
        if len(set(vals)) <= 1:
            continue
        L.append(f"| `{n}` | " + " | ".join(vals) + " |")
    L.append("")
    L.append("## Deltas vs the top entry\n")
    for e in entries[1:]:
        safe = e["ref"].replace("/", "__")
        d = deltas.get(safe, {})
        L.append(f"### {e['rank']}. `{e['ref']}` — {d.get('n_hunks', 0)} changed hunks")
        for h in (d.get("hunks") or [])[:6]:
            L.append(f"- **{h['tag']}**")
            for line in h["base_lines"][:3]:
                L.append(f"  - base: `{line.strip()[:150]}`")
            for line in h["own_lines"][:3]:
                L.append(f"  - own:  `{line.strip()[:150]}`")
        L.append("")
    with open(os.path.join(OUT, "ANALYSIS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"wrote ANALYSIS.md ({len(L)} lines), knobs.json ({len(matrix)} knobs), deltas.json ({len(deltas)} entries)")


if __name__ == "__main__":
    main()
