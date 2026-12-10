#!/usr/bin/env python3
"""One-process Kaggle command channel driven from GitHub Actions.

The development sandbox cannot reach kaggle.com, so every Kaggle interaction
happens inside a workflow run (``.github/workflows/ops.yml``) and its result is
committed back to the branch under ``ops/``.  Each invocation is a single
short-lived task, so a failed step never wedges the loop.

Tasks
-----
state      submissions + leaderboard + quota + our kernels (read only)
push       publish a notebook (``--wait`` also waits for the run to finish)
submit     submit a completed kernel version to the competition
status     one kernel version's run status
output     download a version's output files (logs) into ``ops/output/<ref>``
full       push -> wait -> submit, recording every step
score      poll our submissions until a score appears (bounded)
probe      one-shot environment/auth report (no writes)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / "ops"
COMP = "generalist-gaming-agent"
OUTPUT_FILE = "submission.parquet"   # the name the gateway writes; a code submission uploads nothing
PACE = float(os.environ.get("KAGGLE_PACE_SECONDS", "5"))


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def credentials() -> None:
    token = (os.environ.get("KAGGLE_API_TOKEN") or "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set")
    print(f"::add-mask::<token len {len(token)}>")
    cfg = Path.home() / ".kaggle"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "access_token").write_text(token + "\n", encoding="utf-8")
    (cfg / "access_token").chmod(0o600)
    user = (os.environ.get("KAGGLE_USERNAME") or "").strip()
    if user:
        (cfg / "kaggle.json").write_text(
            json.dumps({"username": user, "key": token}), encoding="utf-8")
        (cfg / "kaggle.json").chmod(0o600)
    log(f"credentials written (username={user or 'unknown'})")


def run(args: list[str], timeout: int = 1800, pace: bool = True) -> tuple[int, str]:
    """Run one Kaggle CLI command, retrying only on rate limiting."""
    if pace and PACE:
        time.sleep(PACE)
    delays = [30, 60, 120]
    out, code = "", 1
    for attempt in range(len(delays) + 1):
        log("$ " + " ".join(args))
        try:
            proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, errors="replace", timeout=timeout)
            out, code = proc.stdout or "", proc.returncode
        except subprocess.TimeoutExpired:
            return 124, f"TIMEOUT after {timeout}s"
        log(out.strip()[-3000:])
        low = out.lower()
        if code != 0 and ("429" in out or "too many requests" in low or "rate limit" in low):
            if attempt < len(delays):
                log(f"rate limited; sleeping {delays[attempt]}s")
                time.sleep(delays[attempt])
                continue
        return code, out
    return code, out


def save(name: str, data) -> Path:
    path = OPS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def append_jsonl(name: str, record: dict) -> None:
    path = OPS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def owner() -> str:
    for var in ("KAGGLE_USERNAME", "KAGGLE_OWNER"):
        if os.environ.get(var):
            return os.environ[var].strip()
    data = json.loads((OPS / "identity.json").read_text()) if (OPS / "identity.json").exists() else {}
    return str(data.get("username") or "")


def ref_from(slug: str) -> str:
    if "/" in slug:
        return slug
    who = owner()
    if not who:
        raise SystemExit("cannot resolve owner: set KAGGLE_USERNAME or run the state task first")
    return f"{who}/{slug}"


# --------------------------------------------------------------------------- state
def task_state() -> int:
    data: dict = {"at": now()}
    code, out = run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"])
    data["submissions"] = out
    code, out = run(["kaggle", "competitions", "leaderboard", "-c", COMP, "--show", "--csv"])
    data["leaderboard"] = out
    code, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "50", "--csv"])
    data["kernels"] = out
    # who am I: the first ref of my own kernel listing gives the owner name
    for line in (data.get("kernels") or "").splitlines()[1:]:
        first = line.split(",")[0].strip()
        if "/" in first:
            save("identity.json", {"username": first.split("/")[0], "at": now()})
            break
    save("state.json", data)
    pending = len(re.findall(r"(?i)pending|queued|running", data.get("submissions") or ""))
    today = time.strftime("%Y-%m-%d", time.gmtime())
    used = sum(1 for line in (data.get("submissions") or "").splitlines() if today in line)
    rows = [l for l in (data.get("submissions") or "").splitlines() if l.strip() and not l.lower().startswith("ref")]
    scores = []
    for line in rows:
        for part in line.split(","):
            part = part.strip()
            if re.fullmatch(r"0\.\d{3,6}", part):
                scores.append(float(part))
                break
    summary = {"at": now(), "pending": pending, "used_today": used, "best": max(scores) if scores else None,
               "n_submissions": len(rows), "scores": scores}
    save("summary.json", summary)
    log(json.dumps(summary))
    return 0


# ---------------------------------------------------------------------------- push
def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")


def task_push(notebook: str, slug: str, wait: bool, timeout_min: int, execute: bool = False) -> int:
    nb = Path(notebook)
    if not nb.exists():
        raise SystemExit(f"notebook not found: {nb}")
    if nb.suffix != ".ipynb":
        raise SystemExit("notebook must be a .ipynb")
    ref = ref_from(slug)
    work = ROOT / "ops" / "push" / re.sub(r"[^A-Za-z0-9]+", "_", nb.stem)[:40]
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(nb, work / nb.name)
    side = nb.parent / "kernel-metadata.json"
    meta: dict = {}
    if side.exists():
        meta = json.loads(side.read_text())
    meta.pop("id_no", None)
    meta.update({"id": ref, "code_file": nb.name, "language": "python", "kernel_type": "notebook",
                 "enable_gpu": True, "enable_tpu": False, "enable_internet": False,
                 "is_private": True, "competition_sources": [COMP]})
    meta.setdefault("title", " ".join(p.capitalize() for p in slugify(slug).split("-")))
    if slugify(meta["title"]) != slugify(ref.split("/", 1)[1]):
        meta["title"] = " ".join(p.capitalize() for p in slugify(ref.split("/", 1)[1]).split("-"))
        log(f"title realigned to {meta['title']!r}")
    (work / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    args = ["kaggle", "kernels", "push", "-p", str(work)]
    if not execute:
        args.insert(3, "--no-run")   # the competition rerun is what executes it
    # The account holds two concurrent batch GPU sessions and several other
    # automation runs share it, so a push is refused (with exit 0) while both
    # are busy. Wait for a slot instead of failing the task.
    tries = int(os.environ.get("GPU_SLOT_RETRIES", "7"))
    pause = int(os.environ.get("GPU_SLOT_SLEEP", "420"))
    attempts: list[dict] = []
    for attempt in range(1, tries + 1):
        code, out = run(args, timeout=3600)
        blocked = "Maximum batch GPU session count" in out
        attempts.append({"attempt": attempt, "exit": code, "blocked": blocked, "tail": out[-600:]})
        if not blocked:
            break
        if attempt == tries:
            break
        log(f"both batch GPU sessions are busy; sleeping {pause}s (attempt {attempt}/{tries})")
        time.sleep(pause)
    save("push_attempts.json", {"at": now(), "notebook": str(nb), "attempts": attempts})
    blocked = "Maximum batch GPU session count" in out
    version = None
    match = re.search(r"Kernel version (\d+) successfully (?:pushed|saved)", out)
    if match:
        version = int(match.group(1))
    record = {"at": now(), "notebook": str(nb), "ref": ref, "version": version, "exit": code,
              "blocked_gpu_slots": blocked, "tail": out[-2500:]}
    if blocked and version is None:
        log("no free batch GPU session; retry this task later")
    if version is None:
        # fall back to pulling the metadata, which carries the current version
        probe = ROOT / "ops" / "push" / "_probe"
        shutil.rmtree(probe, ignore_errors=True)
        probe.mkdir(parents=True, exist_ok=True)
        c2, o2 = run(["kaggle", "kernels", "pull", ref, "-p", str(probe), "-m"], timeout=300)
        if c2 == 0:
            m = json.loads((probe / "kernel-metadata.json").read_text()) if (probe / "kernel-metadata.json").exists() else {}
            for key in ("version", "currentVersionNumber"):
                if isinstance(m.get(key), int):
                    version = m[key]
                    break
        record["version"] = version
    save("last_push.json", record)
    append_jsonl("history.jsonl", {"kind": "push", **{k: record[k] for k in ("at", "ref", "version", "exit")}})
    if version is None:
        log("push did not yield a version")
        return 5
    if wait:
        return wait_version(ref, version, timeout_min)
    return 0


def version_state(ref: str, version: int) -> str:
    code, out = run(["kaggle", "kernels", "status", f"{ref}/{version}"], timeout=300)
    low = out.lower()
    for state in ("complete", "error", "canceled", "cancelled", "running", "queued", "unknown"):
        if state in low:
            return state.replace("canceled", "cancelled")
    return "unknown"


def wait_version(ref: str, version: int, timeout_min: int) -> int:
    deadline = time.time() + timeout_min * 60
    while True:
        state = version_state(ref, version)
        log(f"{ref}/{version} -> {state}")
        save("last_status.json", {"at": now(), "ref": ref, "version": version, "state": state})
        if state in ("complete", "error", "cancelled"):
            return 0 if state == "complete" else 7
        if time.time() > deadline:
            log("wait timed out")
            return 8
        time.sleep(45)


def task_status(ref: str, version: int | None) -> int:
    ref = ref_from(ref)
    if version is None:
        version = latest_version(ref)
    if version is None:
        log("no version found")
        return 6
    state = version_state(ref, version)
    save("last_status.json", {"at": now(), "ref": ref, "version": version, "state": state})
    log(f"{ref}/{version} -> {state}")
    return 0


def task_versions(slug: str, explicit: int | None = None) -> int:
    """Run state of the recent versions of one kernel (no GPU needed)."""
    ref = ref_from(slug)
    latest = explicit or latest_version(ref)
    candidates = range(max(1, latest - 4), latest + 1) if latest else range(1, 9)
    out: dict[str, str] = {}
    for version in candidates:
        code, raw = run(["kaggle", "kernels", "status", f"{ref}/{version}"], timeout=300)
        state = "unknown"
        for name in ("complete", "error", "canceled", "cancelled", "running", "queued"):
            if name in (raw or "").lower():
                state = name
                break
        out[str(version)] = f"{state} ({raw.strip().splitlines()[-1][:120] if raw.strip() else ''})"
    save("last_versions.json", {"at": now(), "ref": ref, "versions": out})
    log(json.dumps(out, indent=1))
    return 0


def latest_version(ref: str) -> int | None:
    probe = ROOT / "ops" / "push" / "_probe"
    shutil.rmtree(probe, ignore_errors=True)
    probe.mkdir(parents=True, exist_ok=True)
    code, _ = run(["kaggle", "kernels", "pull", ref, "-p", str(probe), "-m"], timeout=300)
    meta_path = probe / "kernel-metadata.json"
    if code == 0 and meta_path.exists():
        meta = json.loads(meta_path.read_text())
        log(f"pulled metadata keys: {sorted(meta)}")
        for key in ("version", "currentVersionNumber"):
            if isinstance(meta.get(key), int) and meta[key] > 0:
                return int(meta[key])
    last = json.loads((OPS / "last_push.json").read_text()) if (OPS / "last_push.json").exists() else {}
    if last.get("ref") == ref and last.get("version"):
        return int(last["version"])
    return None


# -------------------------------------------------------------------------- submit
def submit_sdk(ref: str, version: int, message: str) -> tuple[int, str]:
    """Submit through the SDK: the raised exception carries Kaggle's reason."""
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except Exception as exc:                       # noqa: BLE001
        return 1, f"sdk unavailable: {exc!r}"
    try:
        api = KaggleApi()
        api.authenticate()
        response = api.competition_submit_code(file_name=OUTPUT_FILE, message=message,
                                               competition=COMP, kernel=ref,
                                               kernel_version=int(version))
        return 0, str(response)
    except Exception as exc:                       # noqa: BLE001
        body = getattr(getattr(exc, "response", None), "text", "") or ""
        return 1, f"{type(exc).__name__}: {str(exc)[:400]} | body={body[:800]}"


def task_submit(slug: str, version: int | None, message: str, force: bool = False) -> int:
    ref = ref_from(slug)
    if version is None:
        version = latest_version(ref)
    if version is None:
        log("cannot resolve a kernel version")
        return 6
    state = version_state(ref, version)
    if state in ("error", "cancelled"):
        log(f"refusing to submit {ref}/{version}: state={state}")
        save("last_submit.json", {"at": now(), "ref": ref, "version": version,
                                  "state": state, "submitted": False})
        return 7
    code, out = submit_sdk(ref, int(version), message)
    log(out)
    if code:
        # the CLI adds nothing on a 400; keep the SDK message only
        log("SDK submission rejected")
    record = {"at": now(), "ref": ref, "version": version, "message": message,
              "exit": code, "submitted": code == 0, "tail": out[-2500:]}
    save("last_submit.json", record)
    append_jsonl("history.jsonl", {"kind": "submit", "at": record["at"], "ref": ref,
                                   "version": version, "exit": code})
    return 0 if code == 0 else 9


# -------------------------------------------------------------------------- output
def task_output(ref: str, version: int | None) -> int:
    ref = ref_from(ref)
    dest = OPS / "output" / re.sub(r"[^A-Za-z0-9]+", "_", ref)
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    args = ["kaggle", "kernels", "output", ref, "-p", str(dest)]
    if version:
        args = ["kaggle", "kernels", "output", f"{ref}/{version}", "-p", str(dest)]
    code, out = run(args, timeout=900)
    files = sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file())[:80]
    save("last_output.json", {"at": now(), "ref": ref, "version": version, "exit": code,
                              "files": files, "tail": out[-1500:]})
    for name in files[:20]:
        log(f"  {name} ({dest / name})")
    # Surface kernel log content: a submission400 usually means the run died
    # early and never wrote submission.parquet, and the log says why.
    for name in [n for n in files if n.endswith(".log")][:3]:
        p = dest / name
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        log(f"--- {name} ({len(text)} bytes) head ---")
        log(text[:6000])
        if len(text) > 11000:
            log(f"--- {name} tail ---")
            log(text[-5000:])
    return 0 if code == 0 else 10


# ---------------------------------------------------------------------------- full
def task_full(notebook: str, slug: str, message: str, wait_min: int, timeout_min: int) -> int:
    execute = True  # never --no-run: that version has no output file to submit
    # A submitted version must have produced its output file, which only a real
    # run does: `--no-run` saves a version that Kaggle marks COMPLETE with no
    # output, and CreateCodeSubmission then answers 400 "Did not find provided
    # Notebook Output File" (observed 2026-12-10: c2-hybrid v2, v6-union v1).
    #
    # Two bounded retries guard the two observed failure modes:
    #   * the account has only two batch GPU sessions, so a push can fail with
    #     a slot error and no version - retry every 120 s within the budget;
    #   * a run can ERROR ~2 min in on a transient worker (CUDA unavailable,
    #     seen 2026-12-10 on v6-union v2 and repeatedly on 2026-12-08) - re-push
    #     a fresh version instead of giving up (up to 3 attempts).
    attempts = 3
    last_code = 5
    for attempt in range(1, attempts + 1):
        slot_deadline = time.time() + max(wait_min, 1) * 60
        while True:
            code = task_push(notebook, slug, wait=False, timeout_min=timeout_min, execute=True)
            rec: dict = {}
            try:
                rec = json.loads((OPS / "last_push.json").read_text())
            except Exception:
                pass
            if not (code == 5 and rec.get("blocked_gpu_slots")):
                break
            if time.time() >= slot_deadline:
                log("no free batch GPU session within the budget; giving up")
                return code
            log("no free batch GPU session; retrying in 120 s")
            time.sleep(120)
        if code != 0:
            return code
        last = json.loads((OPS / "last_push.json").read_text())
        ref, version = last["ref"], last["version"]
        log(f"pushed {ref}/{version} (attempt {attempt}/{attempts}); waiting for the run")
        code = wait_version(ref, version, wait_min)
        if code == 0:
            return task_submit(slug, version, message)
        last_code = code
        log(f"run did not complete (exit {code})" + ("; re-pushing" if attempt < attempts else "; not submitting"))
        if attempt < attempts:
            time.sleep(120)
    return last_code


# --------------------------------------------------------------------------- score
def task_ship(notebook: str, slug: str, message: str) -> int:
    """Run the notebook, wait for the run, then submit that exact version.

    The competition's own rerun executes the notebook against the games, so a
    local GPU run would only burn one of the two batch sessions this account
    has. Both steps are recorded under ``ops/``.
    """
    code = task_push(notebook, slug, wait=False, timeout_min=60, execute=True)
    if code != 0:
        log("push failed; not submitting")
        return code
    last = json.loads((OPS / "last_push.json").read_text())
    ref, version = last["ref"], int(last["version"])
    code = wait_version(ref, version, 120)
    if code != 0:
        log("the run did not complete; not submitting")
        return code
    return task_submit(slug, version, message, force=True)


CANDIDATES = OPS / "candidates.json"
PENDING_MAX = int(os.environ.get("PENDING_MAX", "2"))
DAILY_MAX = int(os.environ.get("SUBMISSIONS_PER_DAY", "5"))


def quota() -> tuple[int, int]:
    """(pending, used today). Kaggle refuses a third pending submission."""
    code, out = run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], timeout=300)
    if code != 0:
        return -1, -1
    lines = [l for l in out.splitlines() if l.strip() and not l.lower().startswith("ref")]
    pending = sum(1 for l in lines if re.search(r"PENDING|QUEUED|RUNNING", l, re.I))
    today = time.strftime("%Y-%m-%d", time.gmtime())
    return pending, sum(1 for l in lines if today in l)


def load_queue() -> dict:
    if CANDIDATES.exists():
        return json.loads(CANDIDATES.read_text())
    return {"items": []}


def task_pipeline(max_minutes: int) -> int:
    """Drive the queued candidates as far as the account's limits allow.

    One cycle: skip while two submissions are already pending (Kaggle's own cap)
    or five are used today; otherwise push the next candidate (waiting for a
    batch GPU session), wait for its run, and submit that exact version. Every
    step is persisted, so the next scheduled cycle resumes where this one
    stopped -- the branch keeps making progress after the driving session ends.
    """
    deadline = time.time() + max_minutes * 60
    data = load_queue()
    items = data.get("items") or []
    if not items:
        log("queue is empty")
        return 0
    for item in items:
        if item.get("submitted"):
            continue
        if time.time() > deadline:
            log("cycle budget spent; the next cycle continues")
            return 0
        pending, used = quota()
        log(f"quota: pending={pending} used_today={used}")
        if pending < 0:
            log("could not read the submission list; not burning a slot blindly")
            return 0
        if pending >= PENDING_MAX:
            log(f"{pending} submissions already pending (cap {PENDING_MAX}); waiting for a score")
            return 0
        if used >= DAILY_MAX:
            log(f"{used}/{DAILY_MAX} submissions used today; waiting for the quota to reset")
            return 0
        ref, slug = item["kernel"], item["kernel"].split("/", 1)[1]
        version = item.get("version")
        if not version:
            code = task_push(item["notebook"], slug, wait=False, timeout_min=60, execute=True)
            if code != 0:
                log("push did not produce a version; the next cycle retries")
                return 0
            version = int(json.loads((OPS / "last_push.json").read_text())["version"])
            item["version"], item["pushed_at"] = version, now()
            save("candidates.json", data)
        state = version_state(ref, version)
        log(f"{ref}/{version} -> {state}")
        item["state"] = state
        save("candidates.json", data)
        if state in ("queued", "running", "unknown"):
            budget = max(5, int((deadline - time.time()) / 60))
            if wait_version(ref, version, budget) != 0:
                log("run not finished in this cycle; the next one continues")
                return 0
            item["state"] = "complete"
            save("candidates.json", data)
        if item["state"] != "complete":
            log(f"{ref}/{version} is {item['state']}; skipping it")
            continue
        rc = task_submit(ref, version, item.get("message", "gga candidate"), force=True)
        if rc == 0:
            item["submitted"] = True
            item["submitted_at"] = now()
            save("candidates.json", data)
            log(f"submitted {ref}/{version}")
            return 0
        tail = json.loads((OPS / "last_submit.json").read_text()).get("tail", "")
        if "pending submissions" in tail:
            log("Kaggle is holding two pending submissions; the next cycle retries")
            return 0
        log("submission refused for another reason; leaving the entry for the next cycle")
        return 0
    log("every queued candidate is submitted")
    return 0


def task_score(limit_min: int) -> int:
    deadline = time.time() + limit_min * 60
    while True:
        task_state()
        summary = json.loads((OPS / "summary.json").read_text())
        log(json.dumps(summary))
        if summary.get("pending") == 0:
            return 0
        if time.time() > deadline:
            log("score poll timed out; still pending")
            return 8
        time.sleep(120)


def task_probe() -> int:
    info = {"at": now(), "env_user": owner()}
    code, out = run(["kaggle", "--version"], timeout=120)
    info["cli"] = out.strip()
    code, out = run(["kaggle", "competitions", "list", "-s", "generalist", "--csv"], timeout=300)
    info["competition_lookup_exit"] = code
    info["competition_lookup"] = out[-1500:]
    save("probe.json", info)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["state", "push", "submit", "status", "versions", "output",
                                     "full", "ship", "pipeline", "score", "probe"])
    ap.add_argument("--notebook", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--version", default="")
    ap.add_argument("--message", default="gga agent")
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--run", action="store_true", help="execute the notebook on push (default: --no-run)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--wait-min", type=int, default=90)
    ap.add_argument("--timeout-min", type=int, default=300)
    a = ap.parse_args()
    a.version = int(a.version) if str(a.version).strip().isdigit() else None
    OPS.mkdir(parents=True, exist_ok=True)
    credentials()
    if a.task == "state":
        return task_state()
    if a.task == "probe":
        return task_probe()
    if a.task == "push":
        return task_push(a.notebook, a.slug or "gga-agent", a.wait, a.wait_min, a.run)
    if a.task == "submit":
        return task_submit(a.slug or "gga-agent", a.version, a.message, a.force)
    if a.task == "versions":
        return task_versions(a.slug or "gga-agent", a.version)
    if a.task == "status":
        return task_status(a.slug or "gga-agent", a.version)
    if a.task == "output":
        return task_output(a.slug or "gga-agent", a.version)
    if a.task == "ship":
        return task_ship(a.notebook, a.slug or "gga-agent", a.message)
    if a.task == "full":
        return task_full(a.notebook, a.slug or "gga-agent", a.message, a.wait_min,
                         a.timeout_min, execute=True)
    if a.task == "pipeline":
        return task_pipeline(a.wait_min)
    if a.task == "score":
        return task_score(a.wait_min)
    raise SystemExit("unreachable")


if __name__ == "__main__":
    sys.exit(main())
