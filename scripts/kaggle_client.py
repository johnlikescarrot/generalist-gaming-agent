"""Throttled wrapper around the Kaggle CLI.

The Kaggle API is rate limited per account and this token is shared with other
automation, so every call is paced and 429s are handled with a long, capped
exponential backoff instead of being retried immediately (immediate retries make
the limit worse).

All calls are logged to a file so a failed workflow is still diagnosable from
the committed log.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path

PACE_SECONDS = float(os.environ.get("KAGGLE_PACE_SECONDS", "4"))
RATE_LIMIT_SLEEPS = [int(x) for x in os.environ.get("KAGGLE_429_SLEEPS", "60,120,240,300").split(",")]


def _log_line(logfile: Path | None, text: str) -> None:
    print(text, flush=True)
    if logfile is not None:
        logfile.parent.mkdir(parents=True, exist_ok=True)
        with logfile.open("a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def run(args: list[str], *, logfile: Path | None = None, timeout: int = 900,
        wait_before: bool = True) -> tuple[int, str]:
    """Run a Kaggle CLI command with pacing and 429 backoff."""
    if wait_before and PACE_SECONDS:
        time.sleep(PACE_SECONDS)
    for attempt in range(len(RATE_LIMIT_SLEEPS) + 1):
        _log_line(logfile, f"$ {' '.join(args)}")
        try:
            proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, errors="replace", timeout=timeout, check=False)
            out = proc.stdout or ""
            code = proc.returncode
        except subprocess.TimeoutExpired:
            out, code = f"TIMEOUT after {timeout}s", 124
        _log_line(logfile, out)
        _log_line(logfile, f"[exit {code}]")
        limited = code != 0 and (" 429 " in out or "Too Many Requests" in out
                                 or "rate limit" in out.lower())
        if not limited:
            return code, out
        if attempt >= len(RATE_LIMIT_SLEEPS):
            break
        pause = RATE_LIMIT_SLEEPS[attempt]
        header = re.search(r"[Rr]etry[- ]after[:\s]+(\d+)", out)
        if header:
            pause = max(pause, int(header.group(1)))
        _log_line(logfile, f"[rate limited] sleeping {pause}s before retry #{attempt + 1}")
        time.sleep(pause)
    return code, out


def run_ok(args: list[str], **kwargs) -> tuple[bool, str]:
    code, out = run(args, **kwargs)
    return code == 0, out


def write_access_token(token: str) -> None:
    cfg = Path(os.environ.get("KAGGLE_CONFIG_DIR", str(Path.home() / ".kaggle")))
    cfg.mkdir(parents=True, exist_ok=True)
    path = cfg / "access_token"
    path.write_text(token.strip() + "\n", encoding="utf-8")
    path.chmod(0o600)
