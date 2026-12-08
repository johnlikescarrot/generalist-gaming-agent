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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_client import run as paced_run  # noqa: E402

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


def run(args: list[str], check: bool = False, timeout: int = 600,
        wait_before: bool = True) -> tuple[int, str]:
    """Paced Kaggle CLI call with 429 backoff (scripts/kaggle_client.py)."""
    code, out = paced_run(args, timeout=timeout, wait_before=wait_before)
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
def slugify(value: str) -> str:
    """Kaggle's slug rule: lowercase, runs of non-alphanumerics -> one hyphen."""
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return slug


def title_for_slug(slug: str) -> str:
    return " ".join(part.capitalize() if part.islower() else part for part in slug.split("-"))


def align_title(meta: dict, ref: str) -> dict:
    """Make the title resolve to the kernel id, as Kaggle requires."""
    slug = ref.split("/", 1)[1]
    title = str(meta.get("title") or "")
    if slugify(title) != slugify(slug):
        fixed = title_for_slug(slugify(slug))
        log(f"title {title!r} does not resolve to id {ref!r}; using {fixed!r}")
        meta["title"] = fixed
    return meta


def default_metadata(ref: str, code_file: str, title: str, sidecar: str | None = None) -> dict:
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
    if sidecar and Path(sidecar).exists():
        base = load_json(Path(sidecar), {})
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


def my_username() -> str | None:
    for var in ("KAGGLE_USERNAME", "KAGGLE_OWNER"):
        if os.environ.get(var):
            return os.environ[var].strip()
    return None


def resolve_kernel_ref() -> str:
    """Kernel ref to publish: explicit input, else <credential owner>/<slug>."""
    ref = os.environ.get("KERNEL_REF", "").strip()
    slug = os.environ.get("KERNEL_SLUG", "").strip()
    if ref and "/" in ref:
        return ref
    owner = my_username() or load_json(SUB_DIR / "owner.json", {}).get("username")
    if owner and slug:
        return f"{owner}/{slug}"
    if ref:
        return ref
    raise SystemExit("cannot resolve kernel ref: set KERNEL_REF or KERNEL_SLUG + KAGGLE_USERNAME")


def discover_username() -> str | None:
    """The account behind the token.

    The workbook exports the resolved owner, so a push and a later submit always
    agree even when Kaggle's listing is rate limited.
    """
    for path in (SUB_DIR / "owner.json", ROOT / "intel" / "me.json"):
        data = load_json(path, {})
        if data.get("username"):
            return str(data["username"])
    code, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "1", "--csv"], timeout=120)
    if code == 0:
        for line in out.splitlines()[1:]:
            first = line.split(",")[0].strip()
            if "/" in first:
                return first.split("/")[0]
            if first and not first.lower().startswith("ref"):
                return first
    code, out = run(["kaggle", "kernels", "list", "--group", "mine", "--page-size", "1", "--csv"],
                    timeout=120)
    if code == 0:
        for line in out.splitlines()[1:]:
            first = line.split(",")[0].strip()
            if "/" in first:
                return first.split("/")[0]
    return None


def cmd_push() -> int:
    save_json(SUB_DIR / "push_started.json",
              {"at": now(), "notebook": os.environ.get("NOTEBOOK_PATH"),
               "ref": os.environ.get("KERNEL_REF"), "slug": os.environ.get("KERNEL_SLUG"),
               "title": os.environ.get("KERNEL_TITLE")})
    if not os.environ.get("KAGGLE_USERNAME") and not os.environ.get("KERNEL_REF"):
        found = discover_username()
        if found:
            os.environ["KAGGLE_USERNAME"] = found
            log(f"credential owner: {found}")
    ref = resolve_kernel_ref()
    save_json(SUB_DIR / "owner.json", {"username": ref.split("/")[0], "ref": ref, "at": now()})
    nb = Path(os.environ["NOTEBOOK_PATH"])
    title = os.environ.get("KERNEL_TITLE", "GGA agent")
    work = ROOT / "build" / f"kernel_push_{re.sub(r'[^A-Za-z0-9]+', '_', nb.name)[:40]}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(nb, work / nb.name)
    # `kernels push` uploads every file in the folder; a sibling metadata file
    # would be fine, but a sibling README/NOTICE is not, and other notebooks in
    # the same directory would be published too.
    for extra in work.glob("*"):
        if extra.is_file() and extra.suffix not in (".ipynb", ".json"):
            extra.unlink()
    sidecar = os.environ.get("KERNEL_METADATA") or str(nb.parent / "kernel-metadata.json")
    meta = default_metadata(ref, nb.name, title, sidecar)
    save_json(work / "kernel-metadata.json", meta)
    attempts = []
    code, out = 1, ""
    # Kaggle caps concurrent batch GPU sessions (2 on this account); when both
    # are busy the push fails but the CLI still exits 0. Give slots time to free.
    slot_waits = [int(x) for x in os.environ.get("GPU_SLOT_WAITS", "300,420,480").split(",") if x.strip()]
    for attempt in range(1, len(slot_waits) + 2):
        code, out = run(["kaggle", "kernels", "push", "-p", str(work)], timeout=1800)
        ok = code == 0 and "Kernel push error" not in out
        attempts.append({"attempt": attempt, "exit": code, "ok": ok, "tail": out[-4000:]})
        save_json(SUB_DIR / "push_attempts.json",
                  {"notebook": str(nb), "at": now(), "attempts": attempts, "metadata": meta})
        if ok:
            code = 0
            break
        code = code or 1
        if "Maximum batch GPU session count" in out and attempt <= len(slot_waits):
            wait = slot_waits[attempt - 1]
            log(f"no free GPU session slot; waiting {wait}s before retry")
            time.sleep(wait)
            continue
        # A refused model/dataset source aborts the push; retry without them so the
        # notebook still runs (it will report the missing weights itself).
        if re.search(r"model|dataset|source", out, flags=re.IGNORECASE) and meta.get("model_sources"):
            log("push refused a source; retrying without model_sources")
            meta["model_sources"] = []
            save_json(work / "kernel-metadata.json", meta)
    match = re.search(r"Kernel version (\d+) successfully pushed", out)
    version = int(match.group(1)) if match else None
    record = {"pushed_at": now(), "version": version, "exit": code,
              "metadata": meta, "notebook": str(nb), "attempts": attempts,
              "output_tail": out[-4000:]}
    save_json(SUB_DIR / f"last_push_{re.sub(r'[^A-Za-z0-9]+', '_', Path(nb).stem)[:40]}.json", record)
    save_json(SUB_DIR / "last_push.json", record)
    ledger = load_json(LEDGER, {})
    entry = ledger.setdefault(ref, {"pushes": [], "attempts": []})
    entry["pushes"].append({"version": version, "at": record["pushed_at"], "exit": code})
    save_json(LEDGER, ledger)
    return 0 if code == 0 else 5


# ------------------------------------------------------------------------- submit
def kernel_version(ref: str) -> int | None:
    """Newest version number of our kernel.

    ``kaggle kernels list`` gives refs but not versions, so the version is read
    from the kernel's own metadata (``kaggle kernels pull -m``), which carries
    the ``version`` field of the latest run.
    """
    tmp = ROOT / "build" / "version_probe"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    code, out = run(["kaggle", "kernels", "pull", ref, "-p", str(tmp), "-m"], timeout=300)
    meta = load_json(tmp / "kernel-metadata.json", {})
    shutil.rmtree(tmp, ignore_errors=True)
    for key in ("version", "currentVersionNumber", "current_version_number"):
        value = meta.get(key)
        if isinstance(value, int) and value > 0:
            return value
    if isinstance(meta.get("version"), str) and meta["version"].isdigit():
        return int(meta["version"])
    match = re.search(r"version (\d+)", out or "")
    return int(match.group(1)) if match else None


def cmd_submit() -> int:
    if not os.environ.get("KAGGLE_USERNAME") and not os.environ.get("KERNEL_REF"):
        found = discover_username()
        if found:
            os.environ["KAGGLE_USERNAME"] = found
            log(f"credential owner: {found}")
    ref = resolve_kernel_ref()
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
        save_json(SUB_DIR / "last_submit.json",
                  {"at": now(), "ref": ref, "state": "no-version",
                   "reason": "kernels list did not return this ref", "submitted": False})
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
        log(f"version {version} is {state}; nothing submitted (it will be retried)")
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
    code, out = run(["kaggle", "competitions", "leaderboard", "-c", COMPETITION, "--show"])
    status["leaderboard_exit"] = code
    status["leaderboard_tail"] = out[-4000:]
    rows = []
    for line in (status.get("leaderboard_tail") or "").splitlines():
        parts = [p for p in line.split() if p]
        if len(parts) >= 5 and parts[0].isdigit() and re.fullmatch(r"0\.\d{3,6}", parts[-1]):
            rows.append({"team_id": parts[0], "team": " ".join(parts[1:-3]) or parts[1],
                         "score": float(parts[-1])})
    status["leaderboard_top"] = rows[:25]
    status["leaderboard_best"] = rows[0]["score"] if rows else None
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


# ---------------------------------------------------------------------- autopilot
def pending_submissions() -> tuple[int, int]:
    """(pending count, submissions seen today) from the competition's own list."""
    code, out = run(["kaggle", "competitions", "submissions", "-c", COMPETITION, "--csv"], timeout=180)
    if code != 0:
        return -1, -1
    (SUB_DIR / "submissions.csv").write_text(out, encoding="utf-8")
    lines = [l for l in out.splitlines() if l.strip() and not l.lower().startswith("ref")]
    pending = sum(1 for l in lines if re.search(r"PENDING|QUEUED|RUNNING|NONE", l, re.IGNORECASE))
    today = time.strftime("%Y-%m-%d", time.gmtime())
    today_count = sum(1 for l in lines if today in l)
    return pending, today_count


def cmd_autopilot() -> int:
    """One self-driving cycle: wait only if something is already scoring.

    1. If a submission is still pending, nothing is submitted (Kaggle charges a
       GPU session per submission and a slot per notebook run).
    2. Respect the 5-per-day limit.
    3. Push the notebook (the push itself waits for a free GPU session slot),
       wait for that version to finish, submit it, and record everything.
    """
    pending, today = pending_submissions()
    save_json(SUB_DIR / "quota.json",
              {"at": now(), "pending": pending, "today": today,
               "limit_per_day": int(os.environ.get("SUBMISSIONS_PER_DAY", "5"))})
    if pending < 0:
        log("could not read submissions; refusing to burn a GPU slot blindly")
        return 0
    if pending > 0:
        log(f"{pending} submission(s) still scoring; waiting instead of submitting")
        return 0
    limit = int(os.environ.get("SUBMISSIONS_PER_DAY", "5"))
    if today >= limit:
        log(f"{today}/{limit} submissions used today; waiting")
        return 0
    code = cmd_push()
    if code != 0:
        log("push failed (probably no free GPU session yet); retrying next cycle")
        return code
    return cmd_submit()


def main() -> int:
    write_credentials()
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    funcs = {"push": cmd_push, "submit": cmd_submit, "status": cmd_status,
             "autopilot": cmd_autopilot}
    if mode not in funcs:
        raise SystemExit(f"unknown mode {mode!r}; use one of {sorted(funcs)}")
    return funcs[mode]()


if __name__ == "__main__":
    sys.exit(main())
