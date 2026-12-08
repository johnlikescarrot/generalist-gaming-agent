#!/usr/bin/env python3
"""Fetch the top-scoring competition kernels *with metadata* for analysis.

Unlike ``collect_entries.py`` (which builds a broad static report), this keeps
the material needed to rebuild and improve a baseline:

* ``third-party/<rank>_<owner>__<slug>/kernel-metadata.json`` - the pinned
  environment: model sources, dataset sources, competition sources, GPU flag.
* ``third-party/<rank>_.../source.ipynb`` - the notebook itself (trimmed: cell
  outputs and execution counts removed, so a 300 KB kernel becomes ~40 KB).
* ``third-party/INDEX.md`` - ranking, scores, votes, dependency summary.

Provenance and licensing

The notebooks are public Kaggle publications by their respective authors under
the competition's code-sharing terms. They are kept here, with attribution and
unmodified code, **for analysis and for reproducing a baseline**; no authorship
is claimed. See ``third-party/NOTICE.md``.

Rate limits

Kaggle throttles the shared account, so every call is paced and 429s back off
(``scripts/kaggle_client.py``). Progress is committed by the workflow as it goes.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import run as kaggle_run, write_access_token  # noqa: E402

COMPETITION = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("FETCH_DIR", "third-party"))
TOP_N = int(os.environ.get("TOP_N", "10"))
FULL_SOURCE_N = int(os.environ.get("FULL_SOURCE_N", "10"))

NOTICE = """# Third-party notebooks (analysis only)

The notebooks under this directory are **public Kaggle publications by other
competition participants**, copied verbatim (cell outputs stripped) so that a
baseline can be reproduced and improved with attribution.

Their authors, titles and public scores are listed in `INDEX.md`; every
directory is `third-party/<rank>_<owner>__<slug>/` and the notebook file keeps
its original name. Kaggle's competition code-sharing terms apply; see the
competition rules (<https://www.kaggle.com/competitions/generalist-gaming-agent/rules>)
and each notebook page before redistributing further.

Nothing here is executed by this repository's CI. If you extend this work,
keep the upstream credit (the top entries themselves do the same).
"""


def safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")[:100] or "x"


def list_top() -> list[dict]:
    code, out = kaggle_run(["kaggle", "kernels", "list", "--competition", COMPETITION,
                            "--sort-by", "scoreDescending", "--page-size", "100", "--csv"],
                           logfile=OUT / "logs" / "listing.log")
    rows = []
    if code == 0:
        import csv
        import io
        for row in csv.DictReader(io.StringIO(out)):
            low = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            ref = low.get("ref", "")
            if "/" in ref:
                rows.append(low)
    if not rows:
        # The competition listing can be empty when the account cannot see it;
        # fall back to the recorded snapshot so the fetch still works.
        snapshot = ROOT / "research" / "notebooks.json"
        if snapshot.exists():
            for entry in json.loads(snapshot.read_text(encoding="utf-8")):
                rows.append({"ref": entry["ref"], "score": str(entry.get("score", "")),
                             "title": entry.get("ref", "").split("/")[-1]})
    return rows[:TOP_N]


def trim_notebook(path: Path) -> tuple[int, int]:
    """Drop outputs/execution counts; return (bytes_before, bytes_after)."""
    before = path.stat().st_size
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return before, before
    for cell in nb.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    return before, path.stat().st_size


def summarise(meta: dict) -> dict:
    keys = ["dataset_sources", "kernel_sources", "competition_sources", "model_sources"]
    summary = {k: meta.get(k, []) for k in keys}
    summary["enable_gpu"] = meta.get("enable_gpu")
    summary["enable_internet"] = meta.get("enable_internet")
    summary["docker_image"] = meta.get("docker_image")
    return summary


def fetch(rank: int, row: dict) -> dict:
    ref = row["ref"]
    owner, slug = ref.split("/", 1)
    dest = OUT / f"{rank:02d}_{safe(owner)}__{safe(slug)}"
    dest.mkdir(parents=True, exist_ok=True)
    record = {"rank": rank, "ref": ref, "score": row.get("score"),
              "title": row.get("title"), "votes": row.get("totalvotes") or row.get("votes")}

    if not any(dest.glob("*.ipynb")):
        code, out = kaggle_run(["kaggle", "kernels", "pull", ref, "-p", str(dest), "-m"],
                               logfile=OUT / "logs" / f"{rank:02d}_pull.log")
        record["pull_exit"] = code
        if code != 0:
            record["pull_tail"] = out[-600:]
    else:
        record["pull_exit"] = 0
        record["skipped"] = "already present"

    meta_path = dest / "kernel-metadata.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            record["environment"] = summarise(meta)
            record["version"] = meta.get("version")
            record["language"] = meta.get("language")
        except Exception as exc:  # noqa: BLE001
            record["meta_error"] = repr(exc)

    for nb in dest.glob("*.ipynb"):
        if rank > FULL_SOURCE_N:
            nb.unlink(missing_ok=True)
            record["source_kept"] = False
            continue
        before, after = trim_notebook(nb)
        record["source_kept"] = True
        record["notebook"] = nb.name
        record["bytes"] = {"pulled": before, "trimmed": after}
        try:
            cells = json.loads(nb.read_text(encoding="utf-8")).get("cells", [])
            record["cells"] = {"code": sum(1 for c in cells if c.get("cell_type") == "code"),
                               "markdown": sum(1 for c in cells if c.get("cell_type") == "markdown")}
        except Exception:
            pass
    return record


def main() -> int:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is required")
    write_access_token(token)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "NOTICE.md").write_text(NOTICE, encoding="utf-8")
    rows = list_top()
    records = []
    (OUT / "listing.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    for rank, row in enumerate(rows[:TOP_N], start=1):
        try:
            records.append(fetch(rank, row))
        except Exception as exc:  # noqa: BLE001
            records.append({"rank": rank, "ref": row.get("ref"), "fatal": repr(exc)})
        (OUT / "index.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    lines = ["# Top competition code entries", "",
             "Fetched by `scripts/fetch_top_kernels.py`. Environment columns come from each",
             "kernel's own `kernel-metadata.json`, so they are what Kaggle actually ran.", "",
             "| # | Ref | Public score | Votes | GPU | Model sources | Dataset sources |",
             "|---:|---|---:|---:|:---:|---|---|"]
    for r in records:
        env = r.get("environment") or {}
        models = ", ".join(env.get("model_sources") or []) or "-"
        data = ", ".join(env.get("dataset_sources") or []) or "-"
        gpu = "yes" if env.get("enable_gpu") else ("no" if env.get("enable_gpu") is not None else "?")
        lines.append(f"| {r['rank']} | `{r['ref']}` | {r.get('score') or '?'} | "
                     f"{r.get('votes') or '?'} | {gpu} | {models} | {data} |")
    (OUT / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok = sum(1 for r in records if r.get("source_kept"))
    print(f"kept sources for {ok}/{len(records)} entries")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
