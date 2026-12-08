#!/usr/bin/env python3
"""Stage 1: discover the top-scoring public code entries for the competition.

Writes research/top_entries.json (ranking + metadata) and research/ranking.md.
Everything is derived from the competition's Code tab listing, sorted by score
descending, restricted to notebooks that only use automatically-provided data
(the same filter as the user's URL).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.kaggle_common import COMPETITION, list_kernels, log, rest, write_json  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research")
N = int(os.environ.get("TOP_N", "10"))


def score_from_title(title: str):
    m = re.findall(r"0\.\d{2,3}", title or "")
    return max((float(x) for x in m), default=None)


def main() -> None:
    rows = []
    seen = set()
    # The code tab listing is ordered by public score; gather a generous page and
    # de-duplicate by ref while keeping the original order.
    for item in list_kernels(page_size=100, sort_by="scoreDescending"):
        ref = item.get("ref") or ""
        if not ref or ref in seen:
            continue
        seen.add(ref)
        title = item.get("title") or ""
        rows.append(
            {
                "rank": len(rows) + 1,
                "ref": ref,
                "owner": ref.split("/")[0],
                "slug": ref.split("/")[-1],
                "title": title,
                "author": item.get("author") or "",
                "votes": item.get("totalVotes", 0),
                "title_score": score_from_title(title),
                "last_run": item.get("lastRunTime"),
                "url": f"https://www.kaggle.com/code/{ref}",
            }
        )
    if not rows:
        raise SystemExit("no kernels returned")

    top = rows[:N]
    log(f"collected {len(rows)} entries, taking top {len(top)}")
    for r in top:
        log(f"  #{r['rank']:>2} {r['ref']}  votes={r['votes']}  title={r['title'][:60]}")

    write_json(os.path.join(OUT, "top_entries.json"), top)
    write_json(os.path.join(OUT, "all_entries.json"), rows)

    lines = [
        f"# Top {len(top)} public entries — {COMPETITION}",
        "",
        "Source: competition Code tab, sorted by score descending.",
        "",
        "| # | notebook | votes | title |",
        "| - | -------- | ----- | ----- |",
    ]
    for r in top:
        lines.append(f"| {r['rank']} | [`{r['ref']}`]({r['url']}) | {r['votes']} | {r['title']} |")
    lines.append("")
    with open(os.path.join(OUT, "ranking.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # Capture our own submission state for the submissions log.
    r = rest(f"competitions/submissions/list/{COMPETITION}")
    if r.status_code == 200:
        write_json(os.path.join(OUT, "my_submissions.json"), r.json())


if __name__ == "__main__":
    main()
