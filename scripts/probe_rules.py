#!/usr/bin/env python3
"""Why does CreateCodeSubmission return 400 even for a known-good public kernel?

Prints the competition object's full field set (including any rule-acceptance /
entry flags), lists client methods that could accept rules, and tries them.
"""
from __future__ import annotations

import json
import sys

COMP = "generalist-gaming-agent"


def main() -> int:
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    print("=== competition object ===", flush=True)
    try:
        comps = api.competitions_list(search=COMP)
    except Exception as exc:  # noqa: BLE001
        print("competitions_list failed:", exc, flush=True)
        comps = []
    items = comps
    if not isinstance(items, (list, tuple)):
        items = getattr(comps, "competitions", None) or []
    for c in items:
        d = getattr(c, "to_dict", lambda: getattr(c, "__dict__", {}))()
        print(json.dumps(d, default=str, indent=1)[:4000], flush=True)

    print("=== methods mentioning rules / accept / enter / submit ===", flush=True)
    names = [n for n in dir(api)
             if any(k in n.lower() for k in ("rule", "accept", "enter", "join", "submit"))]
    for n in names:
        print("  ", n, flush=True)

    for n in names:
        if "accept" in n.lower() or "rule" in n.lower():
            fn = getattr(api, n, None)
            if not callable(fn):
                continue
            for kwargs in ({"competition": COMP}, {"competition_name": COMP}, {}):
                try:
                    print(f"  calling {n}({kwargs}) ->", flush=True)
                    print("   ", fn(**kwargs), flush=True)
                    break
                except TypeError as exc:
                    print("    TypeError:", exc, flush=True)
                except Exception as exc:  # noqa: BLE001
                    print("    error:", str(exc)[:600], flush=True)
                    break

    print("=== my team / submissions ===", flush=True)
    try:
        subs = api.competition_submissions(COMP)
        for s in subs[:10]:
            print("  ", getattr(s, "ref", "?"), getattr(s, "date", "?"),
                  getattr(s, "status", "?"), repr(getattr(s, "public_score", "?")),
                  getattr(s, "error_description", ""), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("submissions failed:", exc, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
