"""Publish a notebook to Kaggle and submit the resulting version.

Modes
  push    create/update the Kaggle notebook from notebook/<slug>.py (or .ipynb)
  submit  wait for the pushed version, then submit that version's output
  status  record our submissions + public scores in submissions/status.json

Everything is logged to stdout; the workflow commits submissions/ so results
survive (this sandbox cannot read Actions logs or artifacts).
"""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT / "submissions"
LEDGER = SUB / "ledger.json"
SLUG = os.environ.get("KERNEL_SLUG", "gga-generalist-v1")
NOTEBOOK = Path(os.environ.get("NOTEBOOK_PATH", str(ROOT / "notebook" / f"{SLUG}.py")))


def log(m):
    print(m, flush=True)


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def creds():
    tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not tok:
        raise SystemExit("KAGGLE_API_TOKEN not set")
    cfg = Path(os.environ.get("KAGGLE_CONFIG_DIR", str(Path.home() / ".kaggle")))
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "access_token").write_text(tok + "\n")
    (cfg / "access_token").chmod(0o600)


def run(args, timeout=1800, check=False):
    log("$ " + " ".join(args))
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           errors="replace", timeout=timeout)
        out, rc = p.stdout or "", p.returncode
    except subprocess.TimeoutExpired:
        out, rc = f"TIMEOUT {timeout}s", 124
    log(out[-6000:])
    if check and rc:
        raise SystemExit(f"failed ({rc}): {' '.join(args)}")
    return rc, out


def load(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def save(p, d):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(d, indent=2, sort_keys=True) + "\n")


def cmd_push():
    slug = SLUG
    owner = os.environ.get("KAGGLE_OWNER", "johnlikescarrot")
    meta = load(ROOT / "notebook" / "kernel-metadata.json", {})
    work = ROOT / "build" / "push"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy2(NOTEBOOK, work / NOTEBOOK.name)
    meta.update({"id": f"{owner}/{slug}", "code_file": NOTEBOOK.name,
                 "kernel_type": "script", "language": "python", "is_private": True})
    save(work / "kernel-metadata.json", meta)
    rc, out = run(["kaggle", "kernels", "push", "-p", str(work), "--accelerator", "nvidiaRtxPro6000"])
    m = re.search(r"Kernel version (\d+) successfully pushed", out, re.I)
    version = int(m.group(1)) if m else None
    rec = {"at": now(), "version": version, "rc": rc, "tail": out[-2000:], "meta": meta}
    save(SUB / "last_push.json", rec)
    led = load(LEDGER, {})
    led.setdefault(f"{owner}/{slug}", {"pushes": [], "attempts": []})["pushes"].append(
        {"version": version, "at": rec["at"], "rc": rc})
    save(LEDGER, led)
    log(f"PUSH rc={rc} version={version}")
    return 0 if rc == 0 else 5


def _version(ref):
    push = load(SUB / "last_push.json", {})
    if push.get("version"):
        return int(push["version"])
    owner = ref.split("/")[0]
    rc, out = run(["kaggle", "kernels", "list", "--user", owner, "--page-size", "200", "--csv"])
    for line in out.splitlines():
        if ref in line:
            nums = [f for f in line.split(",") if f.strip().isdigit()]
            if nums:
                return int(nums[-1])
    j = None
    try:
        sys.path.insert(0, str(ROOT / "ops"))
        import kgcfg as K
        j = K.jget("GET", "/kernels/pull", params={"userName": ref.split("/")[0],
                                                   "kernelSlug": ref.split("/")[1]})
    except Exception:
        pass
    return ((j or {}).get("metadata") or {}).get("currentVersionNumber")


def cmd_submit():
    ref = load(ROOT / "notebook" / "kernel-metadata.json", {}).get("id") or f"johnlikescarrot/{SLUG}"
    max_wait = float(os.environ.get("MAX_WAIT_MINUTES", "170"))
    message = os.environ.get("SUBMIT_MESSAGE", "GGA v1")
    version = _version(ref)
    log(f"ref={ref} version={version}")
    if version is None:
        return 6
    state, deadline = "unknown", time.time() + max_wait * 60
    while True:
        rc, out = run(["kaggle", "kernels", "status", f"{ref}/{version}"], timeout=300)
        low = out.lower()
        for c in ("complete", "error", "running", "queued", "cancelled"):
            if c in low:
                state = c
                break
        log(f"status={state}")
        if state in ("complete", "error", "cancelled") or time.time() > deadline:
            break
        time.sleep(45)
    led = load(LEDGER, {})
    entry = led.setdefault(ref, {"pushes": [], "attempts": []})
    if state != "complete":
        save(SUB / "last_submit.json", {"state": state, "version": version, "at": now(), "submitted": False})
        return 7
    if any(str(a.get("version")) == str(version) for a in entry.get("attempts", [])):
        log(f"version {version} already submitted")
        return 0
    rc, out = run(["kaggle", "competitions", "submit", "-c", COMP, "-k", ref, "-v", str(version),
                   "-f", "submission.parquet", "-m", message], timeout=900)
    rec = {"version": version, "at": now(), "rc": rc, "message": message,
           "submitted": rc == 0, "tail": out[-2000:]}
    entry.setdefault("attempts", []).append(rec)
    save(LEDGER, led)
    save(SUB / "last_submit.json", rec)
    log(f"SUBMIT rc={rc}")
    return 0 if rc == 0 else 8


def cmd_status():
    st = {"at": now()}
    rc, out = run(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"])
    st["submissions_rc"], st["submissions"] = rc, out
    (SUB / "submissions.csv").write_text(out)
    rc2, out2 = run(["kaggle", "competitions", "leaderboard", "-c", COMP])
    st["leaderboard_tail"] = out2[-3000:]
    scores = [float(x) for x in re.findall(r"(?<![\d.])0\.\d{3,6}(?![\d])", out)]
    st["scores"] = scores
    st["best"] = max(scores) if scores else None
    save(SUB / "status.json", st)
    log(f"best parsed score: {st['best']}")
    return 0


if __name__ == "__main__":
    creds()
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    sys.exit({"push": cmd_push, "submit": cmd_submit, "status": cmd_status}[mode]())
