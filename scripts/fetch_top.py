#!/usr/bin/env python3
"""Discover and download the top-scoring public notebooks of a Kaggle code competition.

Writes text sources/metadata/logs into research/ (committed) and any binary
outputs into collection/ (artifact only). Never executes downloaded code.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

COMP = os.environ.get("COMP", "generalist-gaming-agent")
COMP_ID = os.environ.get("COMP_ID", "165501")
TOP_N = int(os.environ.get("TOP_N", "10"))
ROOT = Path(".")
RES = ROOT / "research"
ENTRIES = RES / "entries"
COLL = ROOT / "collection"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "")

for p in (RES / "listing", ENTRIES, COLL):
    p.mkdir(parents=True, exist_ok=True)


def sh(args, log=None, check=False):
    r = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("$ " + " ".join(args) + "\n" + r.stdout, encoding="utf-8")
    if check and r.returncode:
        raise RuntimeError(f"{args} -> {r.returncode}: {r.stdout[:400]}")
    return r


def api_json(url, out):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "kaggle-api",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = resp.read()
        out.write_bytes(body)
        return json.loads(body)
    except Exception as e:  # noqa: BLE001
        out.write_text(f"ERROR {type(e).__name__}: {e}\n")
        print("api fail", url, e, file=sys.stderr)
        return None


def discover():
    cands = {
        "v1_competition": f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}&sortBy=scoreDescending&pageSize=100",
        "v1_competition_id": f"https://www.kaggle.com/api/v1/kernels/list?competitionId={COMP_ID}&sortBy=scoreDescending&pageSize=100",
        "v1_compdata": f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}&sortBy=scoreDescending&pageSize=100&dataset={COMP}",
    }
    best = None
    for name, url in cands.items():
        data = api_json(url, RES / "listing" / f"{name}.json")
        if isinstance(data, list) and data:
            print(f"{name}: {len(data)} kernels")
            if best is None:
                best = data
    # CLI listing as an extra source (includes ref/title/votes)
    sh(["kaggle", "kernels", "list", "--competition", COMP, "--sort-by", "scoreDescending",
        "--page-size", "100", "--csv"], RES / "listing" / "cli.csv")
    sh(["kaggle", "competitions", "leaderboard", "-c", COMP, "--download", "-p", str(RES / "listing")],
       RES / "listing" / "leaderboard.log")
    return best or []


def normalize(rows):
    out = []
    for r in rows:
        ref = r.get("ref") or f"{r.get('author','')}/{r.get('slug','')}"
        if not ref or "/" not in ref:
            continue
        out.append({
            "ref": ref,
            "title": r.get("title", ""),
            "author": r.get("author", ""),
            "lastRunTime": r.get("lastRunTime", ""),
            "totalVotes": r.get("totalVotes", 0),
            "bestPublicScore": r.get("bestPublicScore") or r.get("score"),
            "medal": r.get("medal"),
            "language": r.get("language"),
        })
    seen, uniq = set(), []
    for r in out:
        if r["ref"] not in seen:
            seen.add(r["ref"])
            uniq.append(r)
    return uniq


def main():
    rows = normalize(discover())
    (RES / "top_entries.json").write_text(json.dumps(rows[:TOP_N], indent=2) + "\n")
    print("top:", [r["ref"] for r in rows[:TOP_N]])

    report = []
    for i, entry in enumerate(rows[:TOP_N], 1):
        ref = entry["ref"]
        slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", ref.replace("/", "__"))[:100]
        edir = ENTRIES / f"{i:02d}_{slug}"
        edir.mkdir(parents=True, exist_ok=True)
        codes = {}
        codes["pull"] = sh(["kaggle", "kernels", "pull", ref, "-p", str(edir), "-m"],
                           COLL / slug / "pull.log").returncode
        codes["meta"] = sh(["kaggle", "kernels", "metadata", ref],
                           COLL / slug / "meta.log").returncode
        codes["files"] = sh(["kaggle", "kernels", "files", ref],
                            COLL / slug / "files.log").returncode
        codes["logs"] = sh(["kaggle", "kernels", "logs", ref],
                           COLL / slug / "execution.log").returncode
        codes["output"] = sh(["kaggle", "kernels", "output", ref, "-p", str(COLL / slug / "output")],
                             COLL / slug / "output.log").returncode
        report.append({**entry, "dir": str(edir), "exit_codes": codes})
        print(i, ref, codes, flush=True)

    (RES / "collection_report.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
