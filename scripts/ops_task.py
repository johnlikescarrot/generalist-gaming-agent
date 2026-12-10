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
    code, out = run(args, timeout=3600)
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


def latest_version(ref: str) -> int | None:
    probe = ROOT / "ops" / "push" / "_probe"
    shutil.rmtree(probe, ignore_errors=True)
    probe.mkdir(parents=True, exist_ok=True)
    code, _ = run(["kaggle", "kernels", "pull", ref, "-p", str(probe), "-m"], timeout=300)
    meta_path = probe / "kernel-metadata.json"
    if code == 0 and meta_path.exists():
        meta = json.loads(meta_path.read_text())
        for key in ("version", "currentVersionNumber"):
            if isinstance(meta.get(key), int) and meta[key] > 0:
                return int(meta[key])
    last = json.loads((OPS / "last_push.json").read_text()) if (OPS / "last_push.json").exists() else {}
    if last.get("ref") == ref and last.get("version"):
        return int(last["version"])
    return None


# -------------------------------------------------------------------------- submit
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
    code, out = 1, ""
    for attempt in range(1, 11):
        code, out = run(["kaggle", "competitions", "submit", "-c", COMP, "-f", OUTPUT_FILE,
                         "-k", ref, "-v", str(version), "-m", message], timeout=900)
        if code == 0:
            break
        low = out.lower()
        if ("pending" in low or "400" in low or "429" in low or "too many" in low) and attempt < 10:
            log(f"submit slot busy/rate-limited (attempt {attempt}/10); sleeping 180s")
            time.sleep(180)
            continue
        break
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
    return 0 if code == 0 else 10


TRANSIENT_CUDA = ("cuda unavailable", "no cuda gpus", "libcuda.so", "cuda driver",
                  "failed to load cuda", "nvidia-smi", "no supported device",
                  "cuda initialization", "no kernel image is available",
                  "invalid device function", "out of memory")


def transient_cuda_sig(text: str) -> str:
    low = (text or "").lower()
    for sig in TRANSIENT_CUDA:
        if sig in low:
            return sig
    return ""


# ---------------------------------------------------------------------------- full
def task_full(notebook: str, slug: str, message: str, wait_min: int, timeout_min: int) -> int:
    waits = [300] * 12 + [420] * 10  # up to ~130 min waiting for batch GPU sessions to free
    max_rerolls = 4
    ref, version = ref_from(slug), None
    for reroll in range(1, max_rerolls + 1):
        code = 1
        for attempt in range(len(waits) + 1):
            code = task_push(notebook, slug, wait=False, timeout_min=timeout_min, execute=True)
            last = json.loads((OPS / "last_push.json").read_text()) if (OPS / "last_push.json").exists() else {}
            if code == 0 and last.get("version"):
                break
            if last.get("blocked_gpu_slots") and attempt < len(waits):
                log(f"GPU slots busy (attempt {attempt + 1}/{len(waits) + 1}); sleeping {waits[attempt]}s")
                time.sleep(waits[attempt])
                continue
            return code
        last = json.loads((OPS / "last_push.json").read_text())
        ref, version = last["ref"], last["version"]
        log(f"pushed {ref}/{version} (worker attempt {reroll}/{max_rerolls}); waiting for GPU run (up to {wait_min}m)")
        code = wait_version(ref, version, wait_min)
        _, klog = run(["kaggle", "kernels", "logs", f"{ref}/{version}"], timeout=600)
        (OPS / "last_kernel_log.txt").write_text(klog or "", encoding="utf-8")
        if code == 0:
            break
        sig = transient_cuda_sig(klog or "")
        if sig and reroll < max_rerolls:
            log(f"transient worker error ({sig!r}); re-rolling worker in 60s")
            time.sleep(60)
            continue
        log("run did not complete; not submitting")
        return code
    sub_rc = task_submit(slug, version, message)
    task_state()
    return sub_rc


# --------------------------------------------------------------------------- score
def task_ship(notebook: str, slug: str, message: str) -> int:
    """Save a version without running it, then submit that version.

    The competition's own rerun executes the notebook against the games, so a
    local GPU run would only burn one of the two batch sessions this account
    has. Both steps are recorded under ``ops/``.
    """
    code = task_push(notebook, slug, wait=False, timeout_min=60, execute=False)
    if code != 0:
        log("push failed; not submitting")
        return code
    last = json.loads((OPS / "last_push.json").read_text())
    return task_submit(slug, int(last["version"]), message, force=True)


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
    ap.add_argument("task", choices=["state", "push", "submit", "status", "output", "full",
                                     "ship", "score", "probe"])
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
    if a.task == "status":
        return task_status(a.slug or "gga-agent", a.version)
    if a.task == "output":
        return task_output(a.slug or "gga-agent", a.version)
    if a.task == "ship":
        return task_ship(a.notebook, a.slug or "gga-agent", a.message)
    if a.task == "full":
        return task_full(a.notebook, a.slug or "gga-agent", a.message, a.wait_min, a.timeout_min)
    if a.task == "score":
        return task_score(a.wait_min)
    raise SystemExit("unreachable")


if __name__ == "__main__":
    sys.exit(main())
