#!/usr/bin/env python3
"""Publish a notebook to Kaggle and submit its newest version to the competition.

Modes
-----
push    Create/update the Kaggle notebook from a local ``.ipynb``
        (``kaggle kernels push``); Kaggle then runs it on its own GPU.
submit  Wait until the pushed version finishes, then submit *that version*
        to the competition (``kaggle competitions submit -k ref -v N``).
status  Dump our own submissions + leaderboard and record them in
        ``submissions/status.json`` (committed by the workflow).

The account used here has no interactive GPU runner, so Kaggle-side execution
is the only way to obtain a real score.  Everything is logged to stdout; the
calling workflow commits the resulting JSON so results are visible in git
(artifact and log downloads are blocked from the development sandbox).

Environment
-----------
KAGGLE_API_TOKEN   credential (required)
KERNEL_REF         ``owner/slug`` of the Kaggle notebook
NOTEBOOK_PATH      local ``.ipynb`` to publish (push)
KERNEL_TITLE       notebook title (push)
KERNEL_METADATA    optional JSON file overriding generated kernel-metadata
SUBMIT_MESSAGE     submission description (submit)
MAX_WAIT_MINUTES   how long to wait for the version to finish (submit)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
SUB_DIR = ROOT / "submissions"
LEDGER = SUB_DIR / "ledger.json"


def log(msg: str) -> None:
    print(msg, flush=True)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def repository_path(value: str, label: str) -> Path:
    """Resolve a workflow path and reject absolute paths or symlink escapes."""
    candidate = Path(value)
    if candidate.is_absolute():
        raise SystemExit(f"{label} must be a repository-relative path")
    resolved = (ROOT / candidate).resolve()
    if not resolved.is_relative_to(ROOT):
        raise SystemExit(f"{label} must stay inside the repository")
    return resolved


def validate_kernel_ref(ref: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", ref):
        raise SystemExit("KERNEL_REF must use the owner/slug format")
    return ref


def write_credentials() -> None:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set")
    cfg = Path(os.environ.get("KAGGLE_CONFIG_DIR", str(Path.home() / ".kaggle")))
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "access_token").write_text(token + "\n", encoding="utf-8")
    (cfg / "access_token").chmod(0o600)
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        (cfg / "kaggle.json").write_text(
            json.dumps({"username": os.environ["KAGGLE_USERNAME"],
                        "key": os.environ["KAGGLE_KEY"]}), encoding="utf-8")
        (cfg / "kaggle.json").chmod(0o600)


def run(args: list[str], check: bool = False, timeout: int = 600) -> tuple[int, str]:
    log(f"$ {' '.join(args)}")
    try:
        proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace", timeout=timeout, check=False)
        out = proc.stdout or ""
        code = proc.returncode
    except subprocess.TimeoutExpired:
        out, code = f"TIMEOUT after {timeout}s", 124
    log(out)
    if check and code:
        raise SystemExit(f"command failed ({code}): {' '.join(args)}")
    return code, out


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- push
def default_metadata(ref: str, code_file: str, title: str) -> dict:
    meta = {
        "id": ref,
        "title": title,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": [COMPETITION],
        "kernel_sources": [],
        "model_sources": [],
    }
    override = os.environ.get("KERNEL_METADATA")
    if override:
        override_path = repository_path(override, "KERNEL_METADATA")
        if not override_path.is_file():
            raise SystemExit(f"KERNEL_METADATA file does not exist: {override_path}")
        base = load_json(override_path, {})
        base.pop("id", None)
        base.pop("code_file", None)
        meta.update(base)
        meta["id"], meta["code_file"] = ref, code_file
    elif (ROOT / "notebook" / "kernel-metadata.json").exists():
        base = load_json(ROOT / "notebook" / "kernel-metadata.json", {})
        base.pop("id", None)
        base.pop("code_file", None)
        meta.update(base)
        meta["id"], meta["code_file"] = ref, code_file
    return meta


def cmd_push() -> int:
    ref = validate_kernel_ref(os.environ["KERNEL_REF"])
    nb = repository_path(os.environ["NOTEBOOK_PATH"], "NOTEBOOK_PATH")
    if not nb.is_file() or nb.suffix.lower() != ".ipynb":
        raise SystemExit(f"NOTEBOOK_PATH must be an existing .ipynb file: {nb}")
    if not nb.is_relative_to(ROOT / "notebook") and not nb.is_relative_to(ROOT / "submissions"):
        raise SystemExit("NOTEBOOK_PATH must be under notebook/ or submissions/.")
    title = os.environ.get("KERNEL_TITLE", "GGA agent")
    work = ROOT / "build" / "kernel_push"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(nb, work / nb.name)
    meta = default_metadata(ref, nb.name, title)
    save_json(work / "kernel-metadata.json", meta)
    code, out = run(["kaggle", "kernels", "push", "-p", str(work)], timeout=1800)
    match = re.search(r"Kernel version (\d+) successfully pushed", out)
    version = int(match.group(1)) if match else None
    record = {"kernel_ref": ref, "pushed_at": now(), "version": version, "exit": code,
              "metadata": meta, "notebook": str(nb),
              "output_tail": out[-3000:]}
    save_json(SUB_DIR / "last_push.json", record)
    ledger = load_json(LEDGER, {})
    entry = ledger.setdefault(ref, {"pushes": [], "attempts": []})
    entry["pushes"].append({"version": version, "at": record["pushed_at"], "exit": code})
    save_json(LEDGER, ledger)
    return 0 if code == 0 else 5


# ------------------------------------------------------------------------- submit
def kernel_version(ref: str) -> int | None:
    """Current version number of a kernel, from the CLI's kernel list."""
    owner = ref.split("/")[0]
    code, out = run(["kaggle", "kernels", "list", "--user", owner, "--page-size", "200", "--csv"])
    if code:
        return None
    for line in out.splitlines():
        if ref in line:
            nums = [f for f in line.split(",") if f.strip().isdigit()]
            if nums:
                return int(nums[-1])
    return None


def cmd_submit() -> int:
    ref = validate_kernel_ref(os.environ["KERNEL_REF"])
    max_wait = float(os.environ.get("MAX_WAIT_MINUTES", "150"))
    if not 0 < max_wait <= 300:
        raise SystemExit("MAX_WAIT_MINUTES must be between 1 and 300")
    message = os.environ.get("SUBMIT_MESSAGE", "gga agent")
    ledger = load_json(LEDGER, {})
    entry = ledger.setdefault(ref, {"pushes": [], "attempts": []})

    version = None
    last = load_json(SUB_DIR / "last_push.json", {})
    if last.get("kernel_ref") == ref and last.get("version"):
        version = int(last["version"])
    if version is None:
        version = kernel_version(ref)
    if version is None:
        log("could not determine kernel version; aborting submit")
        return 6
    log(f"target kernel version: {version}")

    deadline = time.time() + max_wait * 60
    state = "unknown"
    while True:
        code, out = run(["kaggle", "kernels", "status", f"{ref}/{version}"])
        low = out.lower()
        for candidate in ("complete", "error", "running", "queued", "cancelled"):
            if candidate in low:
                state = candidate
                break
        log(f"status={state}")
        if state in ("complete", "error", "cancelled"):
            break
        if time.time() > deadline:
            log("wait timed out")
            break
        time.sleep(30)

    if state != "complete":
        save_json(SUB_DIR / "last_submit.json",
                  {"state": state, "version": version, "at": now(), "submitted": False})
        return 7

    if any(str(a.get("version")) == str(version) for a in entry.get("attempts", [])):
        log(f"version {version} already submitted; not duplicating")
        return 0

    code, out = run(["kaggle", "competitions", "submit", "-c", COMPETITION,
                     "-k", ref, "-v", str(version), "-m", message], timeout=600)
    record = {"version": version, "at": now(), "exit": code, "message": message,
              "submitted": code == 0, "output_tail": out[-2000:]}
    entry.setdefault("attempts", []).append(record)
    save_json(SUB_DIR / "last_submit.json", record)
    save_json(LEDGER, ledger)
    return 0 if code == 0 else 8


# ------------------------------------------------------------------------- status
def cmd_status() -> int:
    status: dict = {"at": now()}
    code, out = run(["kaggle", "competitions", "submissions", "-c", COMPETITION, "--csv"])
    status["submissions_exit"] = code
    status["submissions_csv"] = out
    (SUB_DIR / "submissions.csv").write_text(out, encoding="utf-8")
    code, out = run(["kaggle", "competitions", "leaderboard", "-c", COMPETITION])
    status["leaderboard_exit"] = code
    status["leaderboard_tail"] = out[-4000:]
    scores = []
    for line in status["submissions_csv"].splitlines():
        parts = line.split(",")
        for part in parts:
            part = part.strip()
            if re.fullmatch(r"0\.\d{3,6}", part):
                scores.append(float(part))
                break
    status["parsed_scores"] = scores
    status["best_score"] = max(scores) if scores else None
    save_json(SUB_DIR / "status.json", status)
    log(f"best parsed score: {status['best_score']}")
    return 0 if code == 0 else 9


def main() -> int:
    write_credentials()
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    funcs = {"push": cmd_push, "submit": cmd_submit, "status": cmd_status}
    if mode not in funcs:
        raise SystemExit(f"unknown mode {mode!r}; use one of {sorted(funcs)}")
    return funcs[mode]()


if __name__ == "__main__":
    sys.exit(main())
