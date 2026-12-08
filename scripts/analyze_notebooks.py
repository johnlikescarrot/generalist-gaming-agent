#!/usr/bin/env python3
"""Produce a reproducible, lightweight inventory/keyword analysis of pulled notebooks."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "artifacts/top-entries")
SIGNALS = {
    "models_and_inference": r"qwen|gemma|llm|transformers|sglang|vllm|model|inference",
    "coach_actor_or_async": r"coach|actor|thread|async|background|queue|future",
    "latency_and_timing": r"latency|timeout|seconds|sleep|delay|deadline|frequency|hz|budget",
    "perception_and_coordinates": r"crop|canvas|frame|image|screen|pixel|coordinate|bbox|vision",
    "input_semantics_and_control": r"skip|press_key|release|hold|duration|mouse|click|action|controller|turn",
    "specialized_game_policies": r"solver|asteroid|blarg|cavebot|off_line|game_id|dispatch|strategy",
    "runtime_and_constraints": r"startup|15.min|90.sec|gpu|quant|cache|memory|offline|install",
    "evaluation_and_observability": r"score|leaderboard|log|record|debug|replay|experiment|ablation",
}


def source_text(cell: dict[str, Any]) -> str:
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else str(source)


def load_notebooks(entry: Path) -> list[Path]:
    return sorted(p for p in (entry / "source").rglob("*.ipynb") if p.is_file())


def analyze(path: Path) -> dict[str, Any]:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cells = notebook.get("cells", [])
    code = [source_text(cell) for cell in cells if cell.get("cell_type") == "code"]
    markdown = [source_text(cell) for cell in cells if cell.get("cell_type") == "markdown"]
    all_source = "\n".join(code + markdown)
    outputs = [output for cell in cells for output in cell.get("outputs", [])]
    imports = sorted(set(re.findall(r"(?m)^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", "\n".join(code))))
    import_names = sorted({item for pair in imports for item in pair if item})
    headings = []
    for text in markdown:
        headings.extend(re.findall(r"(?m)^#{1,4}\s+(.+)$", text))
    signals = {key: len(re.findall(pattern, all_source, flags=re.IGNORECASE))
               for key, pattern in SIGNALS.items()}
    return {
        "file": str(path.relative_to(ROOT)),
        "cells": len(cells),
        "code_cells": len(code),
        "markdown_cells": len(markdown),
        "output_cells": sum(bool(cell.get("outputs")) for cell in cells),
        "output_items": len(outputs),
        "source_chars": len(all_source),
        "imports": import_names,
        "section_headings": headings[:40],
        "keyword_signal_counts": signals,
    }


def main() -> int:
    manifest_path = ROOT / "manifest.json"
    if not manifest_path.exists():
        print(f"Missing collection manifest: {manifest_path}", file=sys.stderr)
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = []
    for item in manifest.get("entries", []):
        entry_dir = ROOT / f"{int(item['rank']):02d}_{re.sub(r'[^A-Za-z0-9._-]+', '_', item['ref'].strip('/'))}"
        notebook_reports = []
        errors = []
        for notebook in load_notebooks(entry_dir):
            try:
                notebook_reports.append(analyze(notebook))
            except Exception as exc:  # Preserve a useful report if one notebook is malformed.
                errors.append({"file": str(notebook.relative_to(ROOT)), "error": str(exc)})
        entries.append({"rank": item["rank"], "ref": item["ref"], "title": item.get("title"),
                        "score": item.get("score"), "notebooks": notebook_reports, "errors": errors})

    report = {"method": "notebook cell inventory and keyword counts; counts are heuristic, not semantic judgments",
              "entries": entries}
    (ROOT / "analysis.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                        encoding="utf-8")
    lines = ["# Downloaded notebook analysis", "",
             "This report is generated from the collected notebook files. Keyword counts are a navigation aid, not proof that a feature is implemented or effective. Inspect each notebook and its referenced dependencies before reuse.", ""]
    for entry in entries:
        lines += [f"## {entry['rank']}. {entry['title'] or entry['ref']}", "",
                  f"Kaggle ref: `{entry['ref']}`  |  Public score field: `{entry['score']}`", ""]
        if not entry["notebooks"]:
            lines += ["No `.ipynb` source was successfully downloaded for this entry. See its `logs/` directory.", ""]
        for nb in entry["notebooks"]:
            lines += [f"### `{nb['file']}`", "",
                      f"{nb['cells']} cells ({nb['code_cells']} code, {nb['markdown_cells']} markdown); {nb['output_items']} stored output items; {nb['source_chars']} source characters.",
                      f"Imports: {', '.join(f'`{name}`' for name in nb['imports']) or 'none detected'}.",
                      "Keyword signals (occurrences): " + "; ".join(f"{key.replace('_', ' ')} {count}" for key, count in nb["keyword_signal_counts"].items()) + "."]
            if nb["section_headings"]:
                lines += ["Notebook sections: " + " / ".join(nb["section_headings"][:20]) + "."]
            lines.append("")
        for error in entry["errors"]:
            lines += [f"Analysis error for `{error['file']}`: `{error['error']}`", ""]
    lines += ["## Caveats", "", "The standard CLI download includes source and latest downloadable output files only. It does not guarantee complete input datasets, all historical versions, all execution logs, or access to private dependencies. The collector keeps API stdout/stderr per download and links dependency references through Kaggle metadata.", ""]
    (ROOT / "analysis.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {ROOT / 'analysis.md'} and {ROOT / 'analysis.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
