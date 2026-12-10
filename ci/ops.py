#!/usr/bin/env python3
"""Ops command channel: one script, many tasks, driven by ci/trigger/task.json.

Every task is a small, bounded sequence of `kaggle` CLI / REST calls. Results are
written under ci_state/ and ci_logs/ and committed back to the branch by the
workflow, so a later turn can read them without re-running anything.

tasks
  status    whoami, my kernels, competition submissions (scores), kernel status for SLUG
  collect   refresh the top-N score-descending code entries: notebook, metadata,
            execution log, output file listing and small output files
  push      push NBDIR (notebook + kernel-metadata.json) as a new kernel version, run it
  wait      poll kernels status for SLUG until it leaves queued/running (bounded)
  submit    submit kernel version VERSION to the competition
  poll      poll competition submissions and record any score that appeared
  py        run the python source in task.json["src"] (escape hatch, full API access)
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATE = ROOT / "ci_state"
LOGS = ROOT / "ci_logs"
STATE.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)

TOK = os.environ.get("KAGGLE_API_TOKEN", "")
COMP = os.environ.get("COMP", "generalist-gaming-agent")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")

HDR = {
    "Authorization": f"Bearer {TOK}",
    "User-Agent": "kaggle-api/1.7",
    "Accept": "application/json, */*",
}


def log(msg: str) -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------- helpers
def rest(url: str, method: str = "GET", data=None, timeout: int = 90, raw=False):
    body = None
    h = dict(HDR)
    if data is not None:
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=h, method=method, data=body)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            return r.status, (b if raw else _maybe_json(b))
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:2000].decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def _maybe_json(b: bytes):
    try:
        return json.loads(b)
    except Exception:  # noqa: BLE001
        return b.decode("utf-8", "replace")


def sh(args, timeout: int = 1800, quiet: bool = False):
    """Run a command, return (rc, output). Output is echoed unless quiet."""
    t0 = time.time()
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")
        rc = p.returncode
    except subprocess.TimeoutExpired:
        out, rc = f"TIMEOUT after {timeout}s", 124
    if not quiet:
        log(f"$ {' '.join(map(str, args))} -> rc={rc} ({time.time() - t0:.0f}s)")
        tail = out.strip()
        if tail:
            log(tail[-2500:])
    return rc, out


def whoami() -> str:
    """The Kaggle username behind KAGGLE_API_TOKEN (cached in ci_state/whoami.json)."""
    p = STATE / "whoami.json"
    if p.exists():
        try:
            j = json.loads(p.read_text())
            if j.get("token_len") == len(TOK) and j.get("user"):
                return j["user"]
        except Exception:  # noqa: BLE001
            pass
    user = os.environ.get("OWNER", "")
    if not user:
        st, j = rest("https://www.kaggle.com/api/v1/kernels/list?pageSize=5&group=profile")
        if st == 200 and isinstance(j, list) and j:
            user = j[0]["ref"].split("/")[0]
    if not user:
        rc, out = sh(["kaggle", "kernels", "list", "--mine", "--page-size", "3"], quiet=True)
        m = re.search(r"(\w+)/([\w-]+)\s", out)
        if m:
            user = m.group(1)
    p.write_text(json.dumps({"user": user, "token_len": len(TOK), "utc": now()}))
    return user


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def save(name: str, obj) -> None:
    p = STATE / name
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2)[:2_000_000])
    log(f"wrote {p} ({p.stat().st_size} bytes)")


# ----------------------------------------------------------------------- tasks
def task_status(_args: dict) -> int:
    user = whoami()
    log(f"kaggle user: {user}")
    sh(["kaggle", "kernels", "list", "--mine", "--page-size", "20", "--sort-by", "dateRun"])
    rc, out = sh(["kaggle", "competitions", "submissions", "-c", COMP, "-v"], quiet=True)
    (STATE / "competitions_submissions.csv").write_text(out)
    log(out[-4000:])
    st, j = rest(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    save("submissions.json", j)
    if isinstance(j, list):
        for s in j[:20]:
            log(f"  sub {s.get('ref')} {s.get('date')} {s.get('status')} "
                f"pub={s.get('publicScore')!r} priv={s.get('privateScore')!r} {s.get('description')!r}")
    st, j = rest("https://www.kaggle.com/api/v1/competitions/list?pageSize=20&search=generalist")
    save("competitions.json", j)
    if isinstance(j, list):
        for c in j:
            if c.get("ref") == COMP or c.get("id") == 165501:
                log("competition: " + json.dumps({k: c.get(k) for k in
                                                  ("ref", "id", "deadline", "teamCount", "maxDailySubmissions",
                                                   "numPrizes", "enabledDate")}))
    # our kernel status + newest version
    for slug in [SLUG, "gga-generalist-agent", "gga-arena-submission"]:
        st, j = rest(f"https://www.kaggle.com/api/v1/kernels/status?userName={user}&kernelSlug={slug}")
        log(f"kernel {user}/{slug} status -> {st} {json.dumps(j)[:200] if isinstance(j, (dict, list)) else j}")
    return 0


def _list_top(n: int):
    """Score-descending competition kernels, deduped by ref."""
    out, seen = [], set()
    for page in (1, 2):
        url = (f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}"
               f"&sortBy=scoreDescending&pageSize=50&page={page}")
        st, j = rest(url)
        log(f"kernels/list page={page} -> {st} n={len(j) if isinstance(j, list) else j}")
        if st != 200 or not isinstance(j, list):
            break
        for k in j:
            if k["ref"] not in seen:
                seen.add(k["ref"])
                out.append(k)
        if len(j) < 50:
            break
        time.sleep(2)
    return out[:n]


def task_collect(args: dict) -> int:
    n = int(args.get("n", 10))
    dest = ROOT / args.get("dest", f"top10_{time.strftime('%Y%m%d')}")
    dest.mkdir(parents=True, exist_ok=True)
    st, lb = rest("https://www.kaggle.com/api/v1/competitions/leaderboard/view",
                  method="POST", data={"competitionId": 165501, "pageSize": 50})
    save("leaderboard.json", lb)
    if isinstance(lb, (list, dict)):
        subs = lb.get("submissions") if isinstance(lb, dict) else lb
        for row in (subs or [])[:12]:
            if isinstance(row, dict):
                log(f"  LB {row.get('rank')} {row.get('teamName')} {row.get('score')}")
    cands = _list_top(n)
    save("collect_list.json", cands)
    manifest = {"utc": now(), "competition": COMP, "requested": n, "entries": []}
    for i, k in enumerate(cands, 1):
        ref = k["ref"]
        owner, slug = ref.split("/")
        d = dest / f"{i:02d}_{owner}__{slug}"
        d.mkdir(parents=True, exist_ok=True)
        rec = {kk: k.get(kk) for kk in ("ref", "title", "author", "totalVotes", "lastRunTime",
                                        "totalComments", "medal")}
        rec["rank"] = i
        log(f"\n=== [{i}/{n}] {ref} votes={k.get('totalVotes')} title={k.get('title')!r}")
        # notebook source + metadata (--metadata keeps kernel-metadata.json)
        rc, out = sh(["kaggle", "kernels", "pull", ref, "-p", str(d), "-m"], quiet=True)
        rec["pull_rc"] = rc
        files = sorted(p.name for p in d.iterdir()) if d.exists() else []
        rec["files"] = files
        log(f"pull rc={rc} files={files}")
        # metadata of the current version (sources declared)
        st, meta = rest(f"https://www.kaggle.com/api/v1/kernels/pull/{ref}")
        if st == 200 and isinstance(meta, dict):
            md = meta.get("metadata") or {}
            keep = {kk: md.get(kk) for kk in (
                "ref", "title", "author", "language", "kernelType", "enableGpu", "enableInternet",
                "machineShape", "dockerImageNullable", "currentVersionNumberNullable",
                "datasetDataSources", "kernelDataSources", "competitionDataSources",
                "modelDataSources", "lastRunTime")}
            (d / "api_metadata.json").write_text(json.dumps(keep, indent=2))
            rec["api_metadata"] = keep
            log(f"  version={keep.get('currentVersionNumberNullable')} "
                f"models={keep.get('modelDataSources')} kernels={keep.get('kernelDataSources')}")
        # execution log of the latest run
        st, outj = rest(f"https://www.kaggle.com/api/v1/kernels/output?userName={owner}&kernelSlug={slug}")
        if st == 200 and isinstance(outj, dict):
            (d / "output_meta.json").write_text(json.dumps(
                {kk: (v if kk != "logNullable" else "...") for kk, v in outj.items()}, indent=2)[:200000])
            raw = outj.get("logNullable") or outj.get("log") or ""
            if isinstance(raw, str) and raw.startswith("["):
                try:
                    entries = json.loads(raw)
                    raw = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
                except Exception:  # noqa: BLE001
                    pass
            if raw:
                (d / "run_log.txt").write_text(raw)
                rec["run_log_chars"] = len(raw)
                log(f"  run log {len(raw)} chars")
        # output files: listing, then a best-effort download of everything
        od = d / "output"
        rc, out = sh(["kaggle", "kernels", "output", ref, "-p", str(od)], quiet=True)
        rec["output_rc"] = rc
        if od.exists():
            names = []
            for p in sorted(od.rglob("*")):
                if p.is_file():
                    names.append(f"{p.relative_to(od)}:{p.stat().st_size}")
            rec["output_files"] = names[:200]
            log(f"  output rc={rc} files={len(names)} bytes={sum(p.stat().st_size for p in od.rglob('*') if p.is_file())}")
            if rc != 0:
                log("  output tail: " + out.strip()[-400:])
        manifest["entries"].append(rec)
        time.sleep(1.5)
    (dest / "MANIFEST.json").write_text(json.dumps(manifest, indent=2)[:1_500_000])
    log(f"\ncollect done: {len(manifest['entries'])} entries -> {dest}")
    return 0


def kernel_versions(user: str, slug: str):
    st, j = rest(f"https://www.kaggle.com/api/v1/kernels/list/{user}/{slug}")
    if st == 200:
        return j
    return None


def task_push(args: dict) -> int:
    nbdir = ROOT / args.get("nbdir", "notebook")
    user = whoami()
    meta_p = nbdir / "kernel-metadata.json"
    log(f"pushing {nbdir} as {user} ...")
    log(meta_p.read_text()[:1200])
    rc, out = sh(["kaggle", "kernels", "push", "-p", str(nbdir)], timeout=1800)
    m = re.search(r"[Kk]ernel version\s+(\d+)", out)
    version = int(m.group(1)) if m else None
    rec = {"utc": now(), "nbdir": str(nbdir), "rc": rc, "version": version, "out": out[-3000:]}
    save("last_push.json", rec)
    if "Maximum batch GPU session count" in out:
        log("GPU session limit hit (push did not start a run)")
        return 7
    return 0 if rc == 0 and version else 3


def task_wait(args: dict) -> int:
    user = args.get("owner") or whoami()
    slug = args.get("slug", SLUG)
    timeout = int(args.get("timeout_s", 5400))
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        st, j = rest(f"https://www.kaggle.com/api/v1/kernels/status?userName={user}&kernelSlug={slug}")
        s = (j or {}).get("status") if isinstance(j, dict) else str(j)
        if s != last:
            log(f"[{now()}] {user}/{slug} -> {s}")
            last = s
        if s and s.lower() not in ("queued", "running"):
            save("last_status.json", {"user": user, "slug": slug, "status": s,
                                      "failure": (j or {}).get("failureMessage") if isinstance(j, dict) else None,
                                      "utc": now()})
            st2, outj = rest(f"https://www.kaggle.com/api/v1/kernels/output?userName={user}&kernelSlug={slug}")
            if isinstance(outj, dict):
                raw = outj.get("logNullable") or ""
                if isinstance(raw, str) and raw.startswith("["):
                    try:
                        raw = "".join(e.get("data", "") for e in json.loads(raw) if isinstance(e, dict))
                    except Exception:  # noqa: BLE001
                        pass
                (STATE / "run_log.txt").write_text(raw or "")
                log("log tail:\n" + "\n".join((raw or "").strip().splitlines()[-30:]))
            return 0 if s in ("complete",) else 5
        time.sleep(45)
    log("wait timed out")
    return 6


def task_submit(args: dict) -> int:
    user = args.get("owner") or whoami()
    slug = args.get("slug", SLUG)
    version = args.get("version") or os.environ.get("VERSION") or ""
    msg = args.get("message") or f"{slug} v{version} arena {now()}"
    body = {"fileName": "submission.parquet", "competitionName": COMP,
            "submissionDescription": msg, "kernelOwner": user, "kernelSlug": slug}
    if version:
        body["kernelVersion"] = int(version)
    st, b = rest("https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
                 method="POST", data=body, timeout=180)
    log(f"CreateCodeSubmission -> {st}\n{json.dumps(b)[:1200] if not isinstance(b, str) else b[:1200]}")
    rec = {"utc": now(), "status": st, "request": body, "response": b if isinstance(b, str) else json.dumps(b)[:2000]}
    hist = STATE / "submit_history.jsonl"
    with hist.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    save("last_submit.json", rec)
    st2, j = rest(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    if isinstance(j, list):
        save("submissions.json", j)
        for s in j[:8]:
            log(f"  sub {s.get('ref')} {s.get('status')} pub={s.get('publicScore')!r} {s.get('description')!r}")
    return 0 if st == 200 else 4


def task_poll(_args: dict) -> int:
    st, j = rest(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    if not isinstance(j, list):
        log(f"submissions -> {st} {j}")
        return 3
    save("submissions.json", j)
    rows = []
    for s in j:
        rows.append({"ref": s.get("ref"), "date": s.get("date"), "status": s.get("status"),
                     "public": s.get("publicScore"), "private": s.get("privateScore"),
                     "description": s.get("description")})
        log(f"  {s.get('ref')} {s.get('date')} {s.get('status')} pub={s.get('publicScore')!r} "
            f"priv={s.get('privateScore')!r} {s.get('description')!r}")
    save("submissions_summary.json", rows)
    for fn in ("submissions.json", "submissions_summary.json", "submit_history.jsonl", "last_push.json"):
        pass
    return 0


def _kernel_status(user: str, slug: str):
    st, j = rest(f"https://www.kaggle.com/api/v1/kernels/status?userName={user}&kernelSlug={slug}")
    if isinstance(j, dict):
        return j.get("status"), j.get("failureMessage")
    return str(j), str(j)


def task_ship(args: dict) -> int:
    """push -> wait for that version -> submit it. Survives GPU-slot waits and transient CUDA errors."""
    nbdir = ROOT / args.get("nbdir", "notebook/gga_v5")
    user = whoami()
    slug = args.get("slug") or json.loads((nbdir / "kernel-metadata.json").read_text())["id"].split("/")[1]
    msg = args.get("message") or f"{slug} {now()}"
    wait_s = int(args.get("timeout_s", 3000))
    attempts = int(args.get("attempts", 4))
    version = None
    for k in range(attempts):
        log(f"\n=== ship attempt {k + 1}/{attempts}: push {nbdir} -> {user}/{slug}")
        rc, out = sh(["kaggle", "kernels", "push", "-p", str(nbdir)], timeout=1800)
        if "Maximum batch GPU session count" in out:
            log("GPU session limit; waiting 180 s")
            time.sleep(180)
            continue
        m = re.search(r"[Kk]ernel version\s+(\d+)", out)
        version = int(m.group(1)) if m else version
        log(f"pushed version={version}")
        if version is None:
            time.sleep(60)
            continue
        # wait for this version
        deadline = time.time() + wait_s
        last = None
        while time.time() < deadline:
            s, fail = _kernel_status(user, slug)
            if s != last:
                log(f"  [{now()}] status={s} failure={fail!r}")
                last = s
            if s and s.lower() not in ("queued", "running", ""):
                break
            time.sleep(45)
        s, fail = _kernel_status(user, slug)
        if s == "complete":
            st, b = rest("https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
                         method="POST", data={"fileName": "submission.parquet", "competitionName": COMP,
                                              "submissionDescription": msg, "kernelOwner": user,
                                              "kernelSlug": slug, "kernelVersion": version}, timeout=180)
            log(f"SUBMIT version={version} -> {st} {json.dumps(b)[:600] if not isinstance(b, str) else b[:600]}")
            save("last_ship.json", {"utc": now(), "user": user, "slug": slug, "version": version,
                                    "submit_status": st, "message": msg})
            return 0 if st == 200 else 4
        log(f"version {version} ended {s} ({fail})")
        st, outj = rest(f"https://www.kaggle.com/api/v1/kernels/output?userName={user}&kernelSlug={slug}")
        if isinstance(outj, dict):
            raw = outj.get("logNullable") or ""
            if isinstance(raw, str) and raw.startswith("["):
                try:
                    raw = "".join(e.get("data", "") for e in json.loads(raw) if isinstance(e, dict))
                except Exception:  # noqa: BLE001
                    pass
            (STATE / "run_log.txt").write_text(raw or "")
            log("log tail:\n" + "\n".join((raw or "").strip().splitlines()[-25:]))
        if "CUDA" not in str(fail or "") and "CUDA" not in (raw or "")[:2000]:
            log("not a transient CUDA failure: stopping")
            return 5
        time.sleep(60)
    log("ship failed after all attempts")
    return 6


def _push_with_slot_wait(nbdir: pathlib.Path, user: str, deadline: float):
    """Push a notebook version, waiting out the account-wide GPU session cap. Returns version or None."""
    while time.time() < deadline:
        rc, out = sh(["kaggle", "kernels", "push", "-p", str(nbdir)], timeout=1800)
        if "Maximum batch GPU session count" in out:
            log(f"  GPU session cap reached; sleeping 240 s (deadline in {(deadline - time.time()) / 60:.0f} min)")
            time.sleep(240)
            continue
        m = re.search(r"[Kk]ernel version\s+(\d+)", out)
        if m:
            return int(m.group(1))
        log("  push produced no version; sleeping 60 s")
        time.sleep(60)
    return None


def task_ship_many(args: dict) -> int:
    """Ship several variants in one run: push (waiting for a GPU slot), wait for that version, submit."""
    items = args.get("items") or []
    user = whoami()
    deadline = time.time() + int(args.get("budget_s", 16000))
    wait_s = int(args.get("timeout_s", 2400))
    results = []
    # idempotency: never submit the same kernel version twice, and never re-push a version that already scored
    submitted = set()
    hist_p = STATE / "ship_history.jsonl"
    if hist_p.exists():
        for line in hist_p.read_text().splitlines():
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if r.get("submit") == 200:
                submitted.add((r.get("slug"), r.get("version")))
    log(f"already submitted: {sorted(submitted)}")
    for it in items:
        if (it.get("slug"), int(it["version"]) if it.get("version") else None) in submitted:
            log(f"skip {it.get('slug')} v{it.get('version')}: already submitted")
            continue
        if it.get("submit_only"):
            slug = it["slug"]
            version = int(it["version"]) if it.get("version") else None
            st, b = rest("https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
                         method="POST", data={"fileName": "submission.parquet", "competitionName": COMP,
                                              "submissionDescription": it.get("message") or f"{slug} {now()}",
                                              "kernelOwner": user, "kernelSlug": slug,
                                              **({"kernelVersion": version} if version else {})}, timeout=180)
            log(f"SUBMIT(existing) {slug} v{version} -> {st} "
                f"{json.dumps(b)[:400] if not isinstance(b, str) else b[:400]}")
            results.append({"slug": slug, "version": version, "submit": st, "utc": now(),
                            "submit_only": True})
            with (STATE / "ship_history.jsonl").open("a") as f:
                f.write(json.dumps(results[-1]) + "\n")
            continue
        nbdir = ROOT / it["nbdir"]
        slug = it.get("slug") or json.loads((nbdir / "kernel-metadata.json").read_text())["id"].split("/")[1]
        msg = it.get("message") or f"{slug} {now()}"
        log(f"\n===== ship {slug} from {nbdir} (deadline in {(deadline - time.time()) / 60:.0f} min)")
        version = _push_with_slot_wait(nbdir, user, deadline)
        if version is None:
            log(f"{slug}: no version (deadline hit)")
            results.append({"slug": slug, "version": None, "submit": None})
            continue
        log(f"{slug}: pushed version {version}; waiting for it")
        s, fail, raw = "", "", ""
        dl = time.time() + wait_s
        while time.time() < dl:
            s, fail = _kernel_status(user, slug)
            log(f"  [{now()}] {slug} v{version} status={s} failure={fail!r}")
            if s and s.lower() not in ("queued", "running", ""):
                break
            time.sleep(40)
        if s != "complete":
            log(f"{slug}: version {version} ended {s} ({fail}) - not submitting")
            results.append({"slug": slug, "version": version, "status": s, "submit": None})
            continue
        st, b = rest("https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
                     method="POST", data={"fileName": "submission.parquet", "competitionName": COMP,
                                          "submissionDescription": msg, "kernelOwner": user,
                                          "kernelSlug": slug, "kernelVersion": version}, timeout=180)
        log(f"SUBMIT {slug} v{version} -> {st} {json.dumps(b)[:500] if not isinstance(b, str) else b[:500]}")
        results.append({"slug": slug, "version": version, "status": s, "submit": st,
                        "utc": now(), "message": msg})
        hist = STATE / "ship_history.jsonl"
        with hist.open("a") as f:
            f.write(json.dumps(results[-1]) + "\n")
    save("last_ship_many.json", {"utc": now(), "results": results})
    ok = sum(1 for r in results if r.get("submit") == 200)
    log(f"ship_many: {ok}/{len(results)} submitted")
    try:
        task_ledger({})   # refresh scores/ledger.csv + registry.md in the same run
    except Exception as e:  # noqa: BLE001
        log(f"ledger refresh failed: {e!r}")
    return 0 if ok else 7


def task_ledger(args: dict) -> int:
    """Poll submissions, record every score, and regenerate the ledger + registry tables."""
    st, j = rest(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    if not isinstance(j, list):
        log(f"submissions -> {st} {j}")
        return 3
    save("submissions.json", j)
    rows = []
    for s in j:
        rows.append({"ref": s.get("ref"), "utc": s.get("date"), "status": s.get("status"),
                     "public": s.get("publicScore") or "", "private": s.get("privateScore") or "",
                     "description": s.get("description") or "", "url": s.get("url") or ""})
    known = {}
    ledger = ROOT / "scores/ledger.csv"
    if ledger.exists():
        import csv
        with ledger.open() as f:
            for r in csv.DictReader(f):
                known[str(r["ref"])] = r
    new_scores = []
    for r in rows:
        prev = known.get(str(r["ref"]))
        if r["public"] and (prev is None or prev.get("public") != r["public"]):
            new_scores.append(r)
        known[str(r["ref"])] = r
    ledger.parent.mkdir(exist_ok=True)
    order = sorted(known.values(), key=lambda r: float(r["public"] or 0), reverse=True)
    with ledger.open("w") as f:
        f.write("ref,public,private,status,utc,description,kernel\n")
        for r in order:
            kernel = (r.get("url") or "").split("/code/")[-1].split("?")[0]
            f.write(f'{r["ref"]},{r.get("public", "")},{r.get("private", "")},{r.get("status", "")},'
                    f'{r.get("utc", "")},"{(r.get("description") or "").replace(chr(34), "")}",{kernel}\n')
    log(f"ledger: {len(order)} submissions, {len(new_scores)} new score(s)")
    for r in order[:10]:
        log(f"  {r['public'] or 'pending':>8}  {r['ref']}  {r.get('description', '')[:70]}")
    # registry table (PRs are organized by the score of the notebook they delivered)
    reg = ROOT / "registry.md"
    lines = ["# Notebook submission registry", "",
             "PRs are organized by the public score of the notebook they delivered.",
             "Best-scoring notebook lives in `notebook/` (what the submit workflow pushes).", "",
             "| public score | submission ref | kernel | submitted (UTC) | status | message |",
             "|---|---|---|---|---|---|"]
    for r in order:
        kernel = (r.get("url") or "").split("/code/")[-1].split("?")[0] or "-"
        lines.append(f'| {r["public"] or "pending"} | {r["ref"]} | `{kernel}` | {r.get("utc", "")} '
                     f'| {r.get("status", "")} | {(r.get("description") or "")[:80]} |')
    lines += ["", f"_last run: {now()} — `ci/ops.py ledger`_", ""]
    reg.write_text("\n".join(lines))
    best = order[0]["public"] if order and order[0]["public"] else "pending"
    if new_scores:
        title = f"scores: {best} best public ({order[0]['ref']}) - {now()}"
        (ROOT / "scores/PR_TITLE.txt").write_text(title + "\n")
        log("new scores -> " + title)
    save("scores_state.json", {"utc": now(), "best": best, "new_scores": new_scores})
    return 0


def _submissions():
    st, j = rest(f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMP}")
    return j if isinstance(j, list) else []


def _submitted_versions():
    out = set()
    hist = STATE / "ship_history.jsonl"
    if hist.exists():
        for line in hist.read_text().splitlines():
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if r.get("submit") == 200:
                out.add((r.get("slug"), int(r["version"]) if r.get("version") else None))
    return out


def _try_submit(user: str, slug: str, version, message: str):
    body = {"fileName": "submission.parquet", "competitionName": COMP,
            "submissionDescription": message, "kernelOwner": user, "kernelSlug": slug}
    if version:
        body["kernelVersion"] = int(version)
    st, b = rest("https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
                 method="POST", data=body, timeout=180)
    txt = b if isinstance(b, str) else json.dumps(b)
    log(f"submit {slug} v{version} -> {st} {txt[:400]}")
    rec = {"utc": now(), "slug": slug, "version": version, "submit": st, "message": message}
    with (STATE / "ship_history.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")
    return st, txt


def task_autosubmit(args: dict) -> int:
    """One scheduled cycle: submit the best built variant the account is allowed to submit right now.

    Kaggle rejects a code submission while the team has two pending submissions, and pushes fail
    when both batch GPU sessions are busy - so this is written to do nothing, loudly, in those cases
    and to make progress as soon as either limit clears.
    """
    user = whoami()
    subs = _submissions()
    pending = [s for s in subs if str(s.get("status", "")).lower().endswith("pending")]
    log(f"submissions on record: {len(subs)}, pending: {len(pending)}")
    if len(pending) >= 2:
        log("two pending submissions; nothing to do this cycle")
        task_ledger({})
        return 0
    order = args.get("order") or ["gga-v9-coach-act-relay", "gga-v7-controller-nudge", "gga-v5-union-fixes"]
    done = _submitted_versions()
    described = " | ".join((s.get("description") or "") for s in subs)
    for slug in order:
        st, j = rest(f"https://www.kaggle.com/api/v1/kernels/status?userName={user}&kernelSlug={slug}")
        status = (j or {}).get("status") if isinstance(j, dict) else None
        log(f"candidate {slug}: status={status} ({st})")
        if status != "complete":
            log(f"  {slug} has no completed version yet; skipping this cycle")
            continue
        if any(d[0] == slug for d in done) or slug in described:
            log(f"  {slug} already submitted")
            continue
        # find the version: the kernel metadata carries the current version number
        vst, vj = rest(f"https://www.kaggle.com/api/v1/kernels/pull/{user}/{slug}")
        version = None
        if vst == 200 and isinstance(vj, dict):
            md = vj.get("metadata") or {}
            version = md.get("currentVersionNumberNullable") or md.get("currentVersionNumber")
        log(f"  submitting {slug} version {version}")
        st, txt = _try_submit(user, slug, version, args.get("messages", {}).get(slug, f"{slug} {now()}"))
        if st == 200:
            break
    task_ledger({})
    return 0


def task_py(args: dict) -> int:
    src = args.get("src") or ""
    if not src:
        log("no src")
        return 2
    g = {"__name__": "__ops__", "rest": rest, "sh": sh, "whoami": whoami, "save": save,
         "STATE": STATE, "COMP": COMP, "ROOT": ROOT, "log": log, "json": json,
         "pathlib": pathlib, "time": time, "os": os}
    exec(compile(src, "<task>", "exec"), g)  # noqa: S102
    return 0


TASKS = {"status": task_status, "collect": task_collect, "push": task_push,
         "wait": task_wait, "submit": task_submit, "poll": task_poll, "ship": task_ship,
         "ship_many": task_ship_many, "ledger": task_ledger,
         "autosubmit": task_autosubmit, "py": task_py}


def main() -> int:
    trig = ROOT / (os.environ.get("TRIGGER") or "ci/trigger/task.json")
    spec = json.loads(trig.read_text()) if trig.exists() else {}
    task = os.environ.get("TASK_INPUT") or spec.get("task") or "status"
    args = spec.get("args") or {}
    log(f"== ops task: {task} {json.dumps(args)[:400]} (token len={len(TOK)}) utc={now()}")
    fn = TASKS.get(task)
    if fn is None:
        log(f"unknown task {task!r}; known: {sorted(TASKS)}")
        return 2
    rc = fn(args)
    log(f"== ops task {task} rc={rc}")
    hist = STATE / "task_history.jsonl"
    with hist.open("a") as f:
        f.write(json.dumps({"utc": now(), "task": task, "args": args, "rc": rc}) + "\n")
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
