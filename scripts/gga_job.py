#!/usr/bin/env python3
"""Execute a Kaggle job described by .gga/job.json inside GitHub Actions.

The sandbox this repository is developed in cannot reach kaggle.com, so every
Kaggle interaction (downloading top notebooks, pushing notebook versions,
starting runs, polling submissions) happens here and is committed back to the
branch under .gga/reports/ so it can be read from the sandbox.

Job spec (all optional except ``op``):

    {
      "op": "probe" | "shell",
      "shell": "bash snippet",          # for op == shell
      "id": "unique-report-id"
    }

Downloaded competitor content is untrusted data: it is only ever *fetched* and
statically inspected, never executed.
"""
from __future__ import annotations

import json
import os
import shlex
from datetime import datetime, timezone
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOB = ROOT / ".gga" / "job.json"
REPORTS = ROOT / ".gga" / "reports"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
COMP = "generalist-gaming-agent"


def sh(cmd: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, shell=True, text=True, capture_output=True, **kw)


def kaggle_cli_ready() -> str:
    """Configure the kaggle CLI from KAGGLE_API_TOKEN when possible.

    The classic CLI uses username/key.  The bearer token (KGAT_...) is what the
    new kagglehub client expects, and Kaggle accepts it via the API token file
    layout used by recent CLI releases.  We return a short status string.
    """
    notes = []
    if not TOKEN:
        return "no KAGGLE_API_TOKEN in environment"
    home = Path.home() / ".kaggle"
    home.mkdir(parents=True, exist_ok=True)
    (home / "kaggle.json").chmod(0o600) if (home / "kaggle.json").exists() else None
    env = os.environ.copy()
    env["KAGGLE_API_TOKEN"] = TOKEN
    probe = sh("kaggle --version", env=env)
    notes.append(f"kaggle --version rc={probe.returncode} {probe.stdout.strip()[:120]}")
    api = sh(
        "python -c \"import json,os,requests;"
        "r=requests.get('https://www.kaggle.com/api/v1/competitions/list',"
        "headers={'Authorization':'Bearer '+os.environ['KAGGLE_API_TOKEN']},timeout=30);"
        "print(r.status_code); print(r.text[:300])\"",
        env=env,
    )
    notes.append(f"bearer api probe: {api.stdout.strip()[:400]}{api.stderr.strip()[:200]}")
    return "\n".join(notes)


def ensure_cli() -> str:
    """Make sure the kaggle CLI imports (2.2.5 needs `six` for models.upload_file)."""
    probe = sh("kaggle --version")
    if probe.returncode == 0:
        return probe.stdout.strip()
    sh("python -m pip install -q six kaggle==2.2.5")
    probe = sh("kaggle --version")
    return f"{probe.stdout.strip()} {probe.stderr.strip()[:300]}"


def save_username() -> str:
    """Persist the token's Kaggle username (needed to name our notebook)."""
    res = sh("python scripts/whoami.py", env={**os.environ, "KAGGLE_API_TOKEN": TOKEN})
    lines = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
    user = lines[-1] if lines else ""
    if user and " " not in user and not user.startswith("#"):
        p = ROOT / ".gga/username.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(user + "\n")
        return user
    return f"unknown ({res.stdout[-300:]} {res.stderr[-300:]})"


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    try:
        job = json.loads(JOB.read_text())
    except Exception:
        job = {"op": "probe", "id": "default"}
    job_id = str(job.get("id") or job.get("op") or "job")
    out = REPORTS / f"{job_id}.txt"
    lines: list[str] = [f"# job {job_id}", f"cwd={ROOT}", f"branch={os.environ.get('GH_BRANCH')}"]
    try:
        op = job.get("op", "probe")
        # heartbeat: prove this job actually ran, even if later steps misbehave
        hb = REPORTS / f"HB-{job_id}.txt"
        hb.write_text(f"{datetime.now(timezone.utc).isoformat()} op={op} sha={os.environ.get('GITHUB_SHA','?')[:8]}\n")
        lines.append(f"heartbeat {hb.name}")
        if op == "probe":
            lines.append("## environment")
            lines.append(sh("python -V; pip list 2>/dev/null | head -40").stdout)
            lines.append("## kaggle auth")
            lines.append(ensure_cli())
            lines.append(kaggle_cli_ready())
            lines.append("## competition data mount")
            lines.append(sh("ls -la /kaggle/input 2>&1 | head; ls -la /kaggle 2>&1 | head").stdout)
        elif op == "collect":
            lines.append("## cli\n" + ensure_cli())
            lines.append("## username\n" + save_username())
            batch = job.get("batch")
            if batch:
                os.environ["GGA_BATCH_START"] = str(batch[0])
                os.environ["GGA_BATCH_END"] = str(batch[1])
            res = sh("python scripts/kaggle_collect.py", env={**os.environ, "KAGGLE_API_TOKEN": TOKEN},
                     cwd=str(ROOT))
            lines.append("## stdout\n" + res.stdout[-8000:])
            lines.append("## stderr\n" + res.stderr[-4000:])
            lines.append(f"## rc={res.returncode}")
            poll = sh("python -u scripts/poll_scores.py", env={**os.environ, "KAGGLE_API_TOKEN": TOKEN},
                      cwd=str(ROOT))
            lines.append("## poll\n" + poll.stdout[-2000:] + poll.stderr[-1000:])
            if TOKEN:
                home = Path.home() / ".kaggle"
                home.mkdir(parents=True, exist_ok=True)
        elif op in ("submit", "build"):
            lines.append("## cli\n" + ensure_cli())
            lines.append("## username\n" + save_username())
            entry = job.get("entry")
            res = sh(f"python scripts/build_notebook.py{' --entry ' + entry if entry else ''}", env={**os.environ, "KAGGLE_API_TOKEN": TOKEN}, cwd=str(ROOT))
            lines.append("## build\n" + res.stdout + res.stderr)
            if op == "submit" and res.returncode == 0:
                extra = " ".join(shlex.quote(str(a)) for a in (job.get("submit_args") or []))
                if job.get("entry"):
                    os.environ["GGA_ENTRY"] = job["entry"]
                if job.get("patch"):
                    os.environ["GGA_PATCH"] = job["patch"]
                res2 = sh(f"python -u scripts/run_submission.py {extra}",
                          env={**os.environ, "KAGGLE_API_TOKEN": TOKEN}, cwd=str(ROOT))
                lines.append("## submit\n" + res2.stdout[-8000:] + res2.stderr[-3000:])
                lines.append(f"## submit rc={res2.returncode}")
        elif op == "poll":
            lines.append("## cli\n" + ensure_cli())
            res = sh("python -u scripts/poll_scores.py", env={**os.environ, "KAGGLE_API_TOKEN": TOKEN},
                     cwd=str(ROOT))
            lines.append(res.stdout + res.stderr)
            lines.append(f"## rc={res.returncode}")
        elif op == "full":
            lines.append("## cli\n" + ensure_cli())
            args = " ".join(shlex.quote(str(a)) for a in (job.get("args") or []))
            res = sh(f"python -u scripts/full_run.py {args}",
                     env={**os.environ, "KAGGLE_API_TOKEN": TOKEN}, cwd=str(ROOT))
            lines.append(res.stdout[-12000:] + res.stderr[-2000:])
            lines.append(f"## rc={res.returncode}")
        elif op == "rest_probe":
            lines.append("## rest probe\n" + sh("python -u scripts/rest_probe.py",
                                                env={**os.environ, "KAGGLE_API_TOKEN": TOKEN}).stdout)
        elif op == "shell":
            env = os.environ.copy()
            env["KAGGLE_API_TOKEN"] = TOKEN
            res = sh(job["shell"], env=env, cwd=str(ROOT))
            lines.append("## stdout\n" + res.stdout)
            lines.append("## stderr\n" + res.stderr)
            lines.append(f"## rc={res.returncode}")
        else:
            lines.append(f"unknown op {op!r}")
    except Exception:
        lines.append("## FAILED\n" + traceback.format_exc())
    text = "\n".join(lines)
    out.write_text(text)
    print(text[:20000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
