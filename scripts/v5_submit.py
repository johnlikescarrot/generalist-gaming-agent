#!/usr/bin/env python3
"""Push a notebook to Kaggle, wait for its GPU run, then submit that exact version.

This is the one script the ``GGA v5 submit`` workflow runs. It is deliberately
linear and records everything under ``ops/`` so the result is visible in git
from the development sandbox (which cannot reach kaggle.com):

    ops/v5_state.json     every step, every Kaggle response, exit codes
    ops/v5_run_log.txt    the kernel's own log tail (model readiness, errors)
    ops/last_run.log      the tail of this script's own output

Modes (env ``MODE``)
    full     validate -> push (run) -> wait -> submit the version that ran
    submit   submit the newest completed kernel version (no push)
    status   report quota, submissions and the kernel state only

Environment
    KAGGLE_API_TOKEN   credential (required)
    KAGGLE_USERNAME    optional; discovered from a kernel push otherwise
    NOTEBOOK           repository-relative .ipynb
    SLUG               kernel slug (owner/<slug> is derived)
    MESSAGE            submission description
    WAIT_MIN           minutes to wait for the run
    GGA_BRANCH         branch to commit results back to (workflow does the commit)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / "ops"
COMP = "generalist-gaming-agent"
STATE = {"utc_start": None, "steps": [], "push_attempts": [], "result": {}}
PACE = float(os.environ.get("KAGGLE_PACE_SECONDS", "5"))


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%SZ', time.gmtime())}] {msg}", flush=True)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def slug_tag() -> str:
    """Every record is namespaced by kernel slug: several candidates share this workflow."""
    slug = (os.environ.get("SLUG") or "gga-agent-v5-guards").strip()
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", slug)


def ready_path() -> Path:
    """The exact kernel version whose run completed (the only one that may be submitted)."""
    return OPS / f"{slug_tag()}_ready.json"


def remember_ready(ref: str, version: int | None) -> None:
    OPS.mkdir(parents=True, exist_ok=True)
    ready_path().write_text(json.dumps({"ref": ref, "version": version, "at": now()}, indent=2) + "\n",
                            encoding="utf-8")


def recall_ready(ref: str) -> int | None:
    try:
        data = json.loads(ready_path().read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    if data.get("ref") != ref:
        return None
    version = data.get("version")
    return int(version) if isinstance(version, int) and version > 0 else None


def state_path() -> Path:
    """A status probe runs alongside the long job, so it writes its own record."""
    name = f"{slug_tag()}_state.json" if (os.environ.get("MODE") or "full") != "status" \
        else f"{slug_tag()}_status.json"
    return OPS / name


def save() -> None:
    OPS.mkdir(parents=True, exist_ok=True)
    state_path().write_text(json.dumps(STATE, indent=2) + "\n", encoding="utf-8")


def step(name: str, **fields) -> None:
    STATE["steps"].append({"utc": now(), "step": name, **fields})
    log(f"{name}: {json.dumps(fields)[:400]}")
    save()


def credentials() -> None:
    token = (os.environ.get("KAGGLE_API_TOKEN") or "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is not set")
    print(f"::add-mask::{token}")
    cfg = Path.home() / ".kaggle"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "access_token").write_text(token + "\n", encoding="utf-8")
    (cfg / "access_token").chmod(0o600)
    user = (os.environ.get("KAGGLE_USERNAME") or "").strip()
    if user:
        (cfg / "kaggle.json").write_text(json.dumps({"username": user, "key": token}), encoding="utf-8")
        (cfg / "kaggle.json").chmod(0o600)
    log(f"credentials written (username={user or 'discovered later'})")


def run(args: list[str], timeout: int = 1800, pace: bool = True) -> tuple[int, str]:
    """One Kaggle CLI call, retrying only on rate limiting / transport errors."""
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
        log(out.strip()[-2500:])
        low = out.lower()
        limited = code != 0 and ("429" in out or "too many requests" in low or "rate limit" in low)
        if limited and attempt < len(delays):
            log(f"rate limited; sleeping {delays[attempt]}s")
            time.sleep(delays[attempt])
            continue
        return code, out
    return code, out


def discover_username() -> str | None:
    user = (os.environ.get("KAGGLE_USERNAME") or "").strip()
    if user:
        return user
    code, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "3", "--csv"], timeout=180)
    if code == 0:
        for line in out.splitlines()[1:]:
            first = line.split(",")[0].strip()
            if "/" in first:
                return first.split("/")[0]
    # Never build "None/<slug>" kernel refs: Kaggle rejects an empty owner with an
    # opaque error.  Fall back to the account name recorded in committed state.
    for rel in (".gga/username.txt", "research/account.txt", "ops/identity.json"):
        path = ROOT / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix == ".json":
            try:
                value = str(json.loads(text).get("username") or "")
            except Exception:  # noqa: BLE001
                value = ""
        else:
            m = re.search(r"(?:username|user)\s*[:=]\s*([A-Za-z0-9_.-]+)", text)
            value = m.group(1) if m else text.strip().splitlines()[0].strip() if text.strip() else ""
        value = value.strip()
        if re.fullmatch(r"[A-Za-z0-9_.-]+", value or ""):
            log(f"username resolved from committed state ({rel}): {value}")
            return value
    return None


def status_state(ref: str) -> str:
    code, out = run(["kaggle", "kernels", "status", ref], timeout=180)
    low = out.lower()
    if "complete" in low and "incomplete" not in low:
        return "complete"
    if any(w in low for w in ("queued", "running", "pending", "started")):
        return "running"
    if any(w in low for w in ("error", "failed", "cancelled")):
        return "error"
    return f"unknown(rc={code})"


def latest_version(ref: str) -> int | None:
    """Newest version number, from the kernel's own metadata."""
    tmp = Path(tempfile.mkdtemp(prefix="ver_"))
    try:
        run(["kaggle", "kernels", "pull", ref, "-p", str(tmp), "-m"], timeout=300)
        meta_path = tmp / "kernel-metadata.json"
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            for key in ("version", "currentVersionNumber", "current_version_number", "currentVersion", "versionNumber"):
                v = meta.get(key)
                if isinstance(v, int) and v > 0:
                    return v
                if isinstance(v, str) and v.isdigit() and int(v) > 0:
                    return int(v)
    except Exception as e:  # noqa: BLE001
        log(f"version probe failed: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return None


def push(ref: str) -> int | None:
    """kaggle kernels push with GPU-slot retries. Returns the accepted version or None."""
    folder = ROOT / ".push_v5"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    nb = ROOT / os.environ.get("NOTEBOOK", "submissions/v5-guards/gga-agent-v5-guards.ipynb")
    meta_src = nb.parent / "kernel-metadata.json"
    meta = json.loads(meta_src.read_text(encoding="utf-8"))
    meta["id"] = ref
    meta["code_file"] = nb.name
    shutil.copy2(nb, folder / nb.name)
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    log(f"push payload: {sorted(p.name for p in folder.iterdir())}")

    waits = [int(w) for w in os.environ.get("GPU_SLOT_WAITS", "300,420,480,600,600,900").split(",") if w.strip()]
    for attempt in range(1, len(waits) + 2):
        code, out = run(["kaggle", "kernels", "push", "-p", str(folder)], timeout=1800)
        low = out.lower()
        ok = code == 0 and "kernel push error" not in low and "maximum batch gpu" not in low
        m = re.search(r"Kernel version (\d+)", out)
        rec = {"attempt": attempt, "rc": code, "ok": ok, "version": int(m.group(1)) if m else None,
               "tail": out[-1200:]}
        STATE["push_attempts"].append(rec)
        save()
        if ok:
            step("push", attempt=attempt, version=rec["version"])
            return rec["version"]
        if "maximum batch gpu" in low and attempt <= len(waits):
            wait = waits[attempt - 1]
            log(f"no free GPU session; waiting {wait}s")
            time.sleep(wait)
            continue
        if rec["version"]:
            step("push", attempt=attempt, version=rec["version"], note="version reported despite error text")
            return rec["version"]
        return None
    return None


def wait_run(ref: str, minutes: float) -> str:
    deadline = time.time() + minutes * 60
    state = "unknown"
    started = time.time()
    while time.time() < deadline:
        state = status_state(ref)
        step("wait", state=state, left_min=round((deadline - time.time()) / 60, 1))
        # A freshly pushed version can briefly report the PREVIOUS version's
        # 'complete'; never trust a terminal state in the first 120 s.
        if time.time() - started < 120:
            time.sleep(30)
            continue
        if state in ("complete", "error") or state.startswith("unknown"):
            break
        time.sleep(90)
    return state


TRANSIENT = ("cuda unavailable", "no cuda gpus", "libcuda.so", "cuda driver", "failed to load cuda",
             "nvidia-smi", "no supported device", "cuda initialization", "no kernel image is available",
             "invalid device function", "out of memory")


def transient_signature(text: str) -> str:
    """The infrastructure signature behind an ERROR run, or ''.

    The 0.429 stack intermittently lands on a worker without a visible GPU and dies
    with `AssertionError: CUDA unavailable` ~2 min in; the identical cell passes on the
    next worker, so the fix is to re-roll the assignment with a fresh version.
    """
    low = (text or "").lower()
    for sig in TRANSIENT:
        if sig in low:
            return sig
    return ""


def dump_log(ref: str) -> None:
    OPS.mkdir(parents=True, exist_ok=True)
    code, out = run(["kaggle", "kernels", "logs", ref], timeout=600)
    (OPS / f"{slug_tag()}_run_log.txt").write_text(out or "", encoding="utf-8")
    low = (out or "").lower()
    marks = ("flash-next ready", "serving at", "agent error", "traceback", "error", "cuda unavailable")
    keep = [l for l in (out or "").splitlines() if any(m in l.lower() for m in marks)]
    step("run_log", rc=code, chars=len(out or ""), marks=keep[-12:])
    return out or ""


def quota() -> dict:
    code, out = run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"], timeout=180)
    rows = []
    header = (out.splitlines() or [""])[0].split(",")
    for line in out.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) != len(header):
            continue                      # a description with a comma would shift the columns
        row = dict(zip(header, parts))
        rows.append({"ref": row.get("ref", ""), "date": row.get("date", ""),
                     "desc": row.get("description", ""), "status": row.get("status", ""),
                     "public": row.get("publicScore", "")})
    OPS.mkdir(parents=True, exist_ok=True)
    (OPS / f"{slug_tag()}_submissions.csv").write_text(out or "", encoding="utf-8")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    used = sum(1 for r in rows if r["date"].startswith(today))
    return {"rows": rows, "today": used, "pending": sum(1 for r in rows if "PENDING" in r["status"])}


def submit(ref: str, version: int | None) -> bool:
    q = quota()
    step("quota", today=q["today"], pending=q["pending"], recent=q["rows"][:3])
    if q["today"] >= 5:
        step("submit", ok=False, why="daily submission cap reached")
        return False
    msg = os.environ.get("MESSAGE", "v5 guards")
    args = ["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-f", "submission.parquet", "-m", msg]
    if version:
        args += ["-v", str(version)]
    ok, out = False, ""
    for attempt in range(1, int(os.environ.get("SUBMIT_ATTEMPTS", "12")) + 1):
        code, out = run(args, timeout=600)
        ok = code == 0 and "error" not in out.lower()[:800]
        if ok:
            break
        low = out.lower()
        # Kaggle rejects a code submission while an earlier one is still scoring, and
        # 400s the whole request; wait for the slot instead of burning the run.
        if "pending" in low or "400" in low or "429" in low or "too many" in low:
            log(f"submit not accepted (attempt {attempt}); waiting 10 min for the pending slot")
            step("submit_retry", attempt=attempt, tail=out[-300:])
            time.sleep(float(os.environ.get("SUBMIT_WAIT_S", "600")))
            continue
        break
    step("submit", ok=ok, rc=code, version=version, tail=out[-800:])
    if ok:
        STATE["result"]["submitted"] = {"ref": ref, "version": version, "message": msg, "at": now()}
        save()
        q2 = quota()
        STATE["result"]["submissions"] = q2["rows"][:3]
        best = max((float(r["public"]) for r in q2["rows"] if r["public"].strip()), default=None)
        STATE["result"]["best_public"] = best
        write_scores(q2["rows"], best)
        save()
    return ok


def ledger_path() -> Path:
    folder = ROOT / "submissions" / (os.environ.get("LEDGER_DIR") or "v5-guards")
    return folder / "SCORES.md"


LEDGER = ledger_path()
BEGIN = "<!-- v5:scores:begin -->"
END = "<!-- v5:scores:end -->"


def write_scores(rows: list[dict], best: float | None) -> None:
    """Record the account's submissions in a reviewable table (idempotent)."""
    lines = [BEGIN, "", "## v5 submission ledger (written by the Kaggle command channel)", ""]
    lines.append("| submission | created | status | public | description |")
    lines.append("|---:|---|---|---:|---|")
    for r in rows:
        lines.append(f"| {r['ref']} | {r['date'][:19]} | {r['status'].replace('SubmissionStatus.', '')} "
                     f"| {r['public'] or '—'} | {r['desc'][:90]} |")
    lines += ["", f"Best public score of this account: **{best if best is not None else 'none yet'}**.",
              "Target: above the leader's 0.588.", "", END]
    ledger = ledger_path()
    text = "\n".join(lines)
    if ledger.is_file():
        old = ledger.read_text(encoding="utf-8")
        if BEGIN in old and END in old:
            head = old.split(BEGIN)[0]
            tail = old.split(END, 1)[1]
            text = head + text + tail
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(text + "\n", encoding="utf-8")
    log(f"wrote {ledger}")


def main() -> int:
    STATE["utc_start"] = now()
    mode = (os.environ.get("MODE") or "full").strip().lower()
    notebook = os.environ.get("NOTEBOOK", "submissions/v5-guards/gga-agent-v5-guards.ipynb")
    STATE["mode"] = mode
    STATE["notebook"] = notebook
    credentials()
    user = discover_username()
    slug = (os.environ.get("SLUG") or "gga-agent-v5-guards").strip()
    if not user:
        step("whoami", ok=False, why="no Kaggle username (set KAGGLE_USERNAME or commit .gga/username.txt)")
        return 2
    ref = f"{user}/{slug}"
    STATE["kernel_ref"] = ref
    step("whoami", user=user, ref=ref)

    if mode == "log":
        text = dump_log(ref)
        sig = transient_signature(text)
        step("log", signature=sig, chars=len(text or ""),
             head=(text or "")[-1500:])
        return 0

    if mode == "status":
        q = quota()
        best = max((float(r["public"]) for r in q["rows"] if r["public"].strip()), default=None)
        step("status", kernel_state=status_state(ref),
             quota={"today": q["today"], "pending": q["pending"]}, recent=q["rows"][:5], best=best)
        write_scores(q["rows"], best)
        return 0

    version = None
    if mode == "full":
        attempts = int(os.environ.get("MAX_KERNEL_ATTEMPTS", "4"))
        for kernel_attempt in range(1, attempts + 1):
            version = push(ref)
            if version is None:
                step("push", ok=False, why="not accepted (GPU sessions busy?)")
                dump_log(ref)
                return 3
            step("pushed", version=version, kernel_attempt=kernel_attempt)
            state = wait_run(ref, float(os.environ.get("WAIT_MIN", "120")))
            log_text = dump_log(ref)
            if state == "complete":
                break
            sig = transient_signature(log_text)
            STATE.setdefault("kernel_attempts", []).append(
                {"attempt": kernel_attempt, "version": version, "state": state, "signature": sig})
            save()
            if state != "error" or kernel_attempt == attempts:
                step("wait", final=state, note="not submitting a version that did not run")
                return 4
            log(f"run ERRORed with a {sig or 'unknown'} signature; re-rolling the worker with a new version")
            time.sleep(60)
        remember_ready(ref, version)
        latest = latest_version(ref)
        STATE["result"] = {"latest_version": latest, "ready_version": version}
        version = version or latest
        step("version", using=version, ready=recall_ready(ref))
    else:
        state = status_state(ref)
        if state != "complete":
            step("submit", ok=False, why=f"kernel is {state}")
            return 4
        env_ver = (os.environ.get("VERSION") or "").strip()
        version = int(env_ver) if env_ver.isdigit() else (recall_ready(ref) or latest_version(ref))
        step("version", using=version)

    ok = submit(ref, version)
    dump_log(ref)
    return 0 if ok else 5


if __name__ == "__main__":
    rc = main()
    STATE["rc"] = rc
    save()
    tail = []
    try:
        tail = state_path().read_text(encoding="utf-8").splitlines()[-40:]
    except Exception:  # noqa: BLE001
        pass
    OPS.mkdir(parents=True, exist_ok=True)
    log_name = f"last_{slug_tag()}.log" if (os.environ.get("MODE") or "full") != "status" \
        else f"last_{slug_tag()}_status.log"
    (OPS / log_name).write_text("\n".join(tail) + "\n", encoding="utf-8")
    log(f"exit {rc}")
    sys.exit(rc)
