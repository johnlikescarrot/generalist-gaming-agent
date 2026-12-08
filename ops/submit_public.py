#!/usr/bin/env python3
"""Submit an existing public kernel version to the competition.

This is the only route to a score that does not need a GPU session of our own:
``POST /competitions/submit`` with ``kernelRef`` + ``kernelVersionNumber``
re-runs that notebook version against all 32 games.

Trigger config (``triggers/submitpublic.json``)::

    {"ref": "ozertuu/gga-agent-0-429", "version": 22, "message": "..."}

With no ``version`` the newest version of the kernel is used.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402
import kernel_push_submit as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def known_version(ref: str) -> int | None:
    """Version recorded when the entry was downloaded."""
    meta = ROOT / "top10" / "a" / ref.replace("/", "__") / "meta.json"
    if meta.exists():
        try:
            v = json.loads(meta.read_text()).get("version")
            if v:
                return int(v)
        except Exception:  # noqa: BLE001
            pass
    return P.version_of(ref)


def main() -> int:
    cfg = {}
    tp = ROOT / "triggers" / "submitpublic.json"
    if tp.exists():
        try:
            cfg = json.loads(tp.read_text())
        except Exception:  # noqa: BLE001
            cfg = {}
    ref = cfg.get("ref") or "ozertuu/gga-agent-0-429"
    version = cfg.get("version") or known_version(ref)
    message = cfg.get("message") or f"{ref} v{version}"
    print(f"submitting {ref} v{version}: {message}")
    if not version:
        print("no version resolved")
        return 1
    status, body = P.post_json("/competitions/submit", {
        "competitionRef": K.COMPETITION,
        "kernelRef": ref,
        "kernelVersionNumber": int(version),
        "submissionDescription": message[:500],
    })
    print("status", status)
    print(body[:1500])
    (ROOT / "submissions").mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (ROOT / "submissions" / f"{stamp}-public.json").write_text(json.dumps(
        {"ref": ref, "version": version, "message": message,
         "status": status, "body": body[:2000]}, indent=1))
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
