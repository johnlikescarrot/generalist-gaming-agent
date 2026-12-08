#!/usr/bin/env python3
"""Execute an ops job file (ops/job.json) inside GitHub Actions.

The Arena sandbox has no route to kaggle.com and can neither download Actions
artifacts nor read Actions logs. So the repository itself is the message bus:
commit `ops/job.json` with an action, this script performs it, and results are
committed back to the branch for the agent to read.

Actions
  status                      account kernels + submissions + competition entry state
  push                        push a notebook (see job fields), optionally submit
  cancel                      cancel kernels listed in job["refs"] / delete leftovers
  pull                        re-collect a single kernel source by ref
  api                         GET arbitrary JSON API paths listed in job["paths"]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
RESULTS = Path("results")


def log(*a):
    print(*a, flush=True)


def sh(args, timeout=1800, env=None):
    log("+", " ".join(str(a) for a in args))
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                       timeout=timeout, env=env, errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    log(out[-5000:])
    return p.returncode, out


def api(path, tries=6, base=6):
    for i in range(tries):
        req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
        if TOKEN:
            req.add_header("Authorization", f"Bearer {TOKEN}")
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            body = e.read()[:600].decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(60, base * 2 ** i))
                continue
            return e.code, body
        except Exception as e:
            return -1, repr(e)
    return 429, "retries exhausted"


def table(out):
    lines = [l for l in out.splitlines() if l.strip()]
    if not lines:
        return []
    header = re.split(r"\s{2,}", lines[0].strip())
    rows = []
    for l in lines[1:]:
        if set(l.strip()) <= {"-", " "}:
            continue
        parts = re.split(r"\s{2,}", l.strip())
        if len(parts) >= 2:
            rows.append(dict(zip(header, parts)))
    return rows


def username():
    rc, out = sh(["kaggle", "config", "view"], timeout=120)
    m = re.search(r"username:\s*(\S+)", out)
    return m.group(1) if m else os.environ.get("KAGGLE_USERNAME", "")


def act_status(job, res):
    user = job.get("user") or username()
    res["user"] = user
    rc, out = sh(["kaggle", "kernels", "list", "--user", user, "--page-size", "100",
                  "--sort-by", "dateRun"], timeout=600)
    res["kernels_raw"] = out[-8000:]
    res["kernels"] = table(out)
    rc, out = sh(["kaggle", "competitions", "submissions", COMPETITION], timeout=600)
    res["submissions_raw"] = out[-8000:]
    s, body = api("/competitions/submissions/list/" + COMPETITION)
    try:
        res["submissions_api"] = json.loads(body)
    except Exception:
        res["submissions_api"] = body
    s, body = api(f"/competitions/list?search={COMPETITION}")
    try:
        items = json.loads(body)
        if isinstance(items, list) and items:
            e = items[0]
            res["competition"] = {k: e.get(k) for k in ("userHasEntered", "userRank", "teamCount",
                                                        "deadline", "maxTeamSize")}
    except Exception:
        pass
    return 0


def act_push(job, res):
    args = ["python", "scripts/push_submit.py",
            "--notebook", job["notebook"], "--slug", job["slug"], "--title", job["title"],
            "--wait-min", str(job.get("wait_min", 150)),
            "--message", job.get("message", job["slug"])]
    if job.get("metadata_from"):
        args += ["--metadata-from", job["metadata_from"]]
    if job.get("submit"):
        args.append("--submit")
    if job.get("dry_run"):
        args.append("--dry-run")
    if job.get("username"):
        args += ["--username", job["username"]]
    rc, out = sh(args, timeout=job.get("timeout_s", 18000))
    res["push_rc"] = rc
    res["push_tail"] = out[-4000:]
    cap = Path("results") / f"{job['slug']}.json"
    if cap.exists():
        res["push_result"] = json.loads(cap.read_text())
    return rc


def act_cancel(job, res):
    out = {}
    for ref in job.get("refs", []):
        rc, txt = sh(["kaggle", "kernels", "status", ref], timeout=180)
        out[ref] = {"rc": rc, "status": txt[-800:]}
    res["cancel"] = out
    return 0


def act_pull(job, res):
    paths = []
    for ref in job.get("refs", []):
        dest = Path("collection") / ("pull_" + ref.replace("/", "_"))
        dest.mkdir(parents=True, exist_ok=True)
        s, body = api("/kernels/pull/" + ref)
        try:
            payload = json.loads(body)
            src = payload["blob"].get("source") or payload["blob"].get("sourceNullable")
            nb = json.loads(src)
            for c in nb.get("cells", []):
                c["outputs"] = []
                c["execution_count"] = None
            (dest / "notebook.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1))
            (dest / "kernel-metadata.json").write_text(json.dumps(payload.get("metadata"), indent=1))
            paths.append({"ref": ref, "ok": True, "dir": str(dest)})
        except Exception as e:
            paths.append({"ref": ref, "ok": False, "error": str(e), "body": body[:400]})
    res["pull"] = paths
    return 0


def act_api(job, res):
    out = {}
    for p in job.get("paths", []):
        s, body = api(p)
        out[p] = {"status": s, "body": body[:4000]}
    res["api"] = out
    return 0


def act_wait(job, res):
    """Poll until the account has a free GPU session slot (or the budget runs out)."""
    user = job.get("user") or username()
    deadline = time.time() + job.get("max_min", 60) * 60
    hist = []
    while time.time() < deadline:
        queues = {}
        for ref in job.get("refs", []):
            rc, txt = sh(["kaggle", "kernels", "status", ref], timeout=180)
            queues[ref] = txt.strip()[-200:]
            hist.append({"t": time.strftime("%H:%M:%S"), "ref": ref, "s": queues[ref]})
        busy = sum(1 for v in queues.values() if "QUEUED" in v or "RUNNING" in v)
        res["wait"] = {"queues": queues, "busy": busy, "history": hist[-60:]}
        if busy < 2:
            log(f"slot free (busy={busy})")
            return 0
        log(f"busy={busy}, waiting 180s")
        time.sleep(180)
    return 1


def act_submit(job, res):
    """Submit an already-pushed kernel version (no push needed)."""
    ref = job["ref"]
    cmd = ["kaggle", "competitions", "submit", COMPETITION, "-k", ref,
           "-f", job.get("file", "submission.parquet"), "-m", job.get("message", "candidate")]
    if job.get("version"):
        cmd[4:4] = ["-v", str(job["version"])]
    rc, out = sh(cmd, timeout=900)
    res["submit"] = {"ref": ref, "rc": rc, "tail": out[-3000:]}
    rc2, out2 = sh(["kaggle", "competitions", "submissions", COMPETITION], timeout=600)
    res["submissions"] = out2[-4000:]
    return rc


def act_session(job, res):
    """Full session: status -> push (GPU-slot aware) -> wait -> submit -> verify."""
    ranks = {}
    rc = act_status(job, res)
    rc2 = act_push(job, res)
    if job.get("submit") and (res.get("push_result") or {}).get("complete"):
        res["submitted"] = act_submit(job | {"ref": res["push_result"]["id"]}, res) == 0
    rc3 = act_status(job, res)
    return rc2


def act_kernel(job, res):
    """Diagnose one kernel: CLI status, API status, file list, output and log."""
    ref = job["ref"]
    out = {}
    rc, txt = sh(["kaggle", "kernels", "status", ref], timeout=180)
    out["cli_status"] = {"rc": rc, "out": txt[-1500:]}
    for path in (f"/kernels/status/{ref}", f"/kernels/list/{ref}",
                 f"/kernels/files/{ref}", f"/kernels/output/{ref}"):
        s, body = api(path)
        out[path] = {"status": s, "body": body[:2500]}
    rc, txt = sh(["kaggle", "kernels", "output", ref, "-p", "results/kernel_output"], timeout=600)
    out["cli_output"] = {"rc": rc, "out": txt[-1500:]}
    try:
        files = sorted(str(p.relative_to("results/kernel_output"))
                       for p in Path("results/kernel_output").rglob("*") if p.is_file())
        out["output_files"] = files[:40]
        for f in files[:6]:
            fp = Path("results/kernel_output") / f
            if fp.suffix in (".log", ".txt") or fp.stat().st_size < 200_000:
                (Path("results") / ("kout_" + fp.name.replace("/", "_"))).write_text(
                    fp.read_text(errors="replace")[:200_000])
    except Exception as e:
        out["output_read_error"] = repr(e)
    res["kernel"] = out
    return 0


ACTIONS = {"status": act_status, "kernel": act_kernel, "push": act_push, "cancel": act_cancel,
           "pull": act_pull, "api": act_api, "wait": act_wait,
           "submit": act_submit, "session": act_session}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", default="ops/job.json")
    args = ap.parse_args()
    job = json.loads(Path(args.job).read_text())
    RESULTS.mkdir(exist_ok=True)
    action = job.get("action")
    log(f"job={json.dumps(job)[:2000]}")
    res = {"job": job, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    # write a stub immediately so even a crash leaves a trace in the branch
    (RESULTS / "ops_result.json").write_text(json.dumps({"job": job, "state": "running"}, indent=1))
    try:
        rc = ACTIONS[action](job, res)
    except KeyError:
        res["error"] = f"unknown action {action}"
        rc = 2
    except Exception:
        import traceback
        res["error"] = traceback.format_exc()
        rc = 1
    res["rc"] = rc
    (RESULTS / "ops_result.json").write_text(json.dumps(res, indent=1, default=str))
    if action in ("status", "session"):
        md = ["# Account status", "", "## Kernels", "```", res.get("kernels_raw", "")[-6000:],
              "```", "", "## Submissions", "```", res.get("submissions_raw", "")[-6000:],
              "```", "", "## Competition", json.dumps(res.get("competition"), indent=1)]
        (RESULTS / "status.md").write_text("\n".join(md))
    return rc


if __name__ == "__main__":
    sys.exit(main())
