#!/usr/bin/env python3
"""Single entry point for every Kaggle/HF action this repo performs.

Run by .github/workflows/gga.yml inside GitHub Actions (the dev sandbox cannot
reach kaggle.com). Each mode publishes plain-text/JSON results under out/ so the
agent can read them back through git.

Modes
  doctor     who am I, what is reachable, submission limits
  probe      competition files, submission limits, existing submissions, LB head
  collect    list top-scoring competition kernels and pull code/notebooks
  analyze    summarise a collected run into reports/analysis.md
  push       push a local notebook to Kaggle and (optionally) submit it
  submit     submit an already-pushed kernel version
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

COMP = "generalist-gaming-agent"
COMP_ID = 165501
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
ENTRIES = ROOT / "entries"
NOTEBOOKS = ROOT / "notebooks"
REPORTS = ROOT / "reports"
for d in (OUT, ENTRIES, NOTEBOOKS, REPORTS):
    d.mkdir(exist_ok=True)


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str))
    log(f"wrote {path.relative_to(ROOT)}")


def run(cmd, timeout=900, check=False):
    log("+ " + " ".join(cmd))
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    tail = (p.stdout or "")[-3000:]
    if tail:
        print(tail)
    if p.stderr:
        print((p.stderr or "")[-2000:], file=sys.stderr)
    if check and p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {' '.join(cmd)}")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def run_retry(cmd, timeout=300, tries=3, wait=25):
    """Run a CLI command with retries (Kaggle 429s are transient)."""
    last = (1, "")
    for i in range(tries):
        try:
            rc, out = run(cmd, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            rc, out = 124, str(e)
        if rc == 0:
            return rc, out
        last = (rc, out)
        if i + 1 < tries:
            log(f"retry {i + 1}/{tries - 1} in {wait}s: {' '.join(cmd)}")
            import time as _t

            _t.sleep(wait * (i + 1))
    return last


def api():
    from kaggle.api.kaggle_api_extended import KaggleApi

    a = KaggleApi()
    a.authenticate()
    return a


def obj_to_dict(o, keep=40):
    d = {}
    for k in dir(o):
        if k.startswith("_") or k.startswith("swagger"):
            continue
        try:
            v = getattr(o, k)
        except Exception:
            continue
        if callable(v):
            continue
        if isinstance(v, (str, int, float, bool)) or v is None:
            d[k] = v
        elif isinstance(v, list) and len(v) <= keep:
            d[k] = [obj_to_dict(x) if hasattr(x, "__dict__") else str(x) for x in v]
        else:
            d[k] = str(v)[:200]
    return d


# --------------------------------------------------------------------------- #
# modes
# --------------------------------------------------------------------------- #

# --------------------------------------------------------------------------- #
# resilient kernel listing (Kaggle rate-limits shared runner IPs -> 429)
# --------------------------------------------------------------------------- #
def _sleep_backoff(attempt: int, base: float = 12.0) -> None:
    import random, time as _t

    delay = min(base * (attempt + 1) + random.uniform(0, 5), 120)
    log(f"backoff {delay:.1f}s")
    _t.sleep(delay)


def list_competition_kernels(page_size: int = 100, retries: int = 6):
    """Return a list of dicts for competition kernels sorted by score descending.

    Tries the public API with exponential backoff, then falls back to scraping
    the code page (which embeds the same listing in its Next.js payload).
    """
    import time as _t

    a = None
    last_err = None
    for attempt in range(retries):
        try:
            a = a or api()
            resp = a.kernels_list_with_response(
                competition=COMP, sort_by="scoreDescending", page_size=page_size, page=1
            )
            kerns = resp.kernels or []
            if kerns:
                rows = []
                for k in kerns:
                    rows.append(
                        {
                            "ref": k.ref,
                            "title": k.title,
                            "author": k.author,
                            "slug": k.slug,
                            "votes": k.total_votes,
                            "version": k.current_version_number,
                            "last_run": str(k.last_run_time),
                            "gpu": k.enable_gpu,
                            "tpu": k.enable_tpu,
                            "internet": k.enable_internet,
                            "machine": k.machine_shape,
                            "datasets": list(k.dataset_data_sources or []),
                            "competitions": list(k.competition_data_sources or []),
                            "models": list(k.model_data_sources or []),
                            "kernels": list(k.kernel_data_sources or []),
                            "docker": k.docker_image,
                            "source": "api",
                        }
                    )
                log(f"api listing ok: {len(rows)} kernels")
                return rows
            log("api listing returned 0 kernels")
        except Exception as e:  # noqa: BLE001
            last_err = e
            log(f"api listing attempt {attempt + 1} failed: {type(e).__name__}: {e}")
        _t.sleep(min(15 * (attempt + 1), 90))
    log(f"falling back to page scrape after API failures ({last_err})")
    rows = scrape_code_page()
    if rows:
        return rows
    raise RuntimeError(f"could not list kernels: {last_err}")


def scrape_code_page(limit: int = 60):
    """Scrape the competition code page for scored kernels (fallback)."""
    import requests

    url = f"https://www.kaggle.com/competitions/{COMP}/code?sortBy=scoreDescending&excludeNonAccessedDatasources=true"
    try:
        r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        html = r.text
        log(f"scrape status={r.status_code} bytes={len(html)}")
    except Exception as e:  # noqa: BLE001
        log(f"scrape failed: {e}")
        return []
    refs = []
    seen = set()
    for m in re.finditer(r'/code/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)', html):
        ref = f"{m.group(1)}/{m.group(2)}"
        if ref not in seen:
            seen.add(ref)
            refs.append(ref)
    rows = [{"ref": r, "source": "scrape"} for r in refs[:limit]]
    log(f"scraped {len(rows)} refs")
    return rows


def mode_doctor(args):
    info = {"env": {k: bool(os.environ.get(k)) for k in ("KAGGLE_API_TOKEN", "GH_PAT", "HF_TOKEN")}}
    a = api()
    info["username"] = getattr(a, "config_values", {}).get("username")
    try:
        lim = a.competition_get_submission_limits(COMP)
        info["limits"] = str(lim)
    except Exception as e:
        info["limits_error"] = f"{type(e).__name__}: {e}"
    try:
        subs = a.competition_submissions(COMP)
        info["n_submissions"] = len(subs or [])
        info["submissions"] = [
            {
                "ref": getattr(s, "ref", None),
                "file": getattr(s, "file_name", None),
                "public": str(getattr(s, "public_score", None)),
                "private": str(getattr(s, "private_score", None)),
                "status": str(getattr(s, "status", None)),
                "date": str(getattr(s, "date", None)),
                "desc": str(getattr(s, "description", ""))[:100],
            }
            for s in (subs or [])[:30]
        ]
    except Exception as e:
        info["subs_error"] = f"{type(e).__name__}: {e}"
    write_json(OUT / "doctor.json", info)
    return info


def mode_probe(args):
    a = api()
    res = {}
    try:
        rows = list_competition_kernels(page_size=100)
        res["kernels_n"] = len(rows)
        res["kernels"] = rows
        write_json(OUT / "probe_kernels.json", rows)
        # how many carry a datasets/competition signature
        res["with_datasets"] = sum(1 for r in rows if r.get("datasets"))
    except Exception as e:
        res["kernels_error"] = traceback.format_exc()
    try:
        files = a.competition_list_files(COMP)
        res["n_files"] = len(files)
        res["files_sample"] = [{"name": f.name, "size": getattr(f, "totalBytes", None)} for f in files[:60]]
        write_json(OUT / "probe_files.json", [{"name": f.name, "size": getattr(f, "totalBytes", None)} for f in files])
    except Exception as e:
        res["files_error"] = f"{type(e).__name__}: {e}"
    try:
        res["limits"] = str(a.competition_get_submission_limits(COMP))
    except Exception as e:
        res["limits_error"] = f"{type(e).__name__}: {e}"
    write_json(OUT / "probe.json", res)
    return res


def mode_collect(args):
    """Pull the top-scoring competition kernels: code, metadata, logs, small outputs."""
    p = argparse.ArgumentParser()
    p.add_argument("--top-n", type=int, default=10)
    p.add_argument("--page-size", type=int, default=100)
    p.add_argument("--per-entry-timeout", type=int, default=180)
    p.add_argument("--no-output", dest="with_output", action="store_false", default=True)
    p.add_argument("--no-logs", dest="with_logs", action="store_false", default=True)
    ns = p.parse_args(shlex.split(args) if isinstance(args, str) else args)

    rows = list_competition_kernels(page_size=min(ns.page_size, 100))
    for i, r in enumerate(rows):
        r.setdefault("rank", i + 1)
    write_json(OUT / "collected_index.json", rows)

    summary_path = OUT / "collect_summary.md"
    lines = [
        "# Top competition kernels (API order, scoreDescending)",
        "",
        "| # | ref | votes | ver | gpu | internet | datasets |",
        "|---:|---|---:|---:|---|---|---|",
    ]
    for i, r in enumerate(rows, 1):
        lines.append(
            f"| {i} | `{r.get('ref')}` | {r.get('votes')} | {r.get('version')} | {r.get('gpu')} | "
            f"{r.get('internet')} | {', '.join(r.get('datasets') or [])[:160]} |"
        )
    summary_path.write_text("\n".join(lines) + "\n")

    statuses = []
    for i, row in enumerate(rows[: ns.top_n], start=1):
        ref = row["ref"]
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "__", ref)
        dest = ENTRIES / f"{i:02d}_{safe}"
        dest.mkdir(parents=True, exist_ok=True)
        write_json(dest / "meta.json", row)
        st = {"ref": ref, "rank": i, "steps": {}}
        have_code = bool(list(dest.glob("*.ipynb")) or list(dest.glob("*.py")))

        # 1) code (retry: pull is the flakiest call)
        if not have_code:
            rc, txt = run_retry(["kaggle", "kernels", "pull", ref, "-p", str(dest), "--metadata"],
                                timeout=ns.per_entry_timeout, tries=3, wait=20)
            if rc != 0 or not (list(dest.glob("*.ipynb")) or list(dest.glob("*.py"))):
                rc, txt = run_retry(["kaggle", "kernels", "pull", ref, "-p", str(dest)],
                                    timeout=ns.per_entry_timeout, tries=3, wait=20)
            st["steps"]["code_rc"] = rc
        else:
            st["steps"]["code_rc"] = "already"
        st["files"] = sorted(f.name for f in dest.iterdir() if f.is_file())

        # 2) logs
        if ns.with_logs and not (dest / "log.txt").exists():
            rc, logs = run_retry(["kaggle", "kernels", "logs", ref],
                                 timeout=ns.per_entry_timeout, tries=2, wait=15)
            if logs.strip() and "failed" not in logs.lower()[:200]:
                (dest / "log.txt").write_text(logs)
            st["steps"]["log_chars"] = len(logs)

        # 3) outputs (small files only)
        if ns.with_output:
            od = dest / "output"
            rc, _ = run_retry(["kaggle", "kernels", "output", ref, "-p", str(od), "-q"],
                              timeout=ns.per_entry_timeout, tries=2, wait=15)
            got = []
            if od.exists():
                for f in sorted(od.rglob("*")):
                    if f.is_file():
                        mb = f.stat().st_size / 1e6
                        rel = str(f.relative_to(dest))
                        if mb > 10:
                            got.append({"file": rel, "mb": round(mb, 1), "pruned": True})
                            f.unlink()
                        else:
                            got.append({"file": rel, "mb": round(mb, 3)})
            st["steps"]["output_files"] = got
        statuses.append(st)
        write_json(dest / "status.json", st)
        write_json(OUT / "collect_status.json", statuses)
    log("collect complete")
    return {"collected": len(rows[: ns.top_n])}


def mode_analyze(args):
    """Deterministic summary of whatever is in entries/ right now."""
    lines = ["# Collected entries", ""]
    idx = OUT / "collected_index.json"
    if idx.exists():
        rows = json.loads(idx.read_text())
        lines += ["| # | ref | votes | ver | gpu | datasets |", "|---:|---|---:|---:|---|---|"]
        for i, r in enumerate(rows[:25], 1):
            lines.append(
                f"| {i} | `{r['ref']}` | {r.get('votes')} | {r.get('version')} | {r.get('gpu')} | {', '.join(r.get('datasets') or [])} |"
            )
    for d in sorted(ENTRIES.glob("*")):
        if not d.is_dir():
            continue
        nbs = list(d.glob("*.ipynb")) + list(d.glob("*.py"))
        lines += ["", f"## {d.name}", ""]
        for nb in nbs:
            size = nb.stat().st_size
            lines.append(f"- `{nb.name}` ({size / 1024:.1f} KB)")
            if nb.suffix == ".py":
                src = nb.read_text(errors="replace")
            else:
                nbj = json.loads(nb.read_text())
                src = "\n".join(
                    "".join(c.get("source", []))
                    for c in nbj.get("cells", [])
                    if c.get("cell_type") == "code"
                )
            lines.append(f"  - code chars: {len(src)}")
            for pat in ("vllm", "sglang", "llama.cpp", "transformers", "Qwen", "coach", "SGLANG", "gga_inference_server"):
                n = len(re.findall(pat, src, re.I))
                if n:
                    lines.append(f"  - `{pat}` x{n}")
        (d / "code.py").write_text(src if nbs else "")
    (REPORTS / "analysis.md").write_text("\n".join(lines))
    log("wrote reports/analysis.md")
    return {}



def mode_research(args):
    """Scrape scored notebook list + competition discussion topics into reports/."""
    import requests

    out = {"scores": [], "topics": []}
    # 1) scored notebook listing from the code page (several sorts)
    for sort in ("scoreDescending", "voteCount"):
        url = (f"https://www.kaggle.com/competitions/{COMP}/code"
               f"?sortBy={sort}&excludeNonAccessedDatasources=true")
        try:
            html = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"}).text
        except Exception as e:  # noqa: BLE001
            log(f"scrape {sort} failed: {e}")
            continue
        # entries look like /code/<user>/<slug> ... "Score: 0.429"
        for m in re.finditer(r'/code/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^"]{0,400}?Score:\s*([0-9.]+)', html, re.S):
            ref, score = f"{m.group(1)}/{m.group(2)}", m.group(3)
            if not any(d["ref"] == ref for d in out["scores"]):
                out["scores"].append({"ref": ref, "score": float(score), "sort": sort})
        log(f"scraped {sort}: {len(out['scores'])} scored refs so far")
    out["scores"].sort(key=lambda d: -d["score"])

    # 2) discussion topics
    try:
        a = api()
        topics = a.competition_list_topics(COMP, sort_by="top", page=1)
        rows = []
        for t in (topics or [])[:60]:
            rows.append({
                "id": getattr(t, "id", None),
                "title": getattr(t, "title", None),
                "votes": getattr(t, "total_votes", getattr(t, "votes", None)),
                "comments": getattr(t, "total_comments", None),
                "author": str(getattr(t, "author_name", getattr(t, "author", None))),
            })
        out["topics"] = rows
        log(f"topics: {len(rows)}")
        # first message of every topic that looks like a solution/write-up
        texts = {}
        for r in rows:
            if not r["id"]:
                continue
            title = (r["title"] or "").lower()
            if not any(k in title for k in ("solution", "approach", "how", "write", "gold", "0.5", "0.4", "agent", "explain", "lessons", "top")):
                continue
            try:
                msgs = a.competition_list_topic_messages(COMP, r["id"], page=1)
                first = (msgs or [None])[0]
                texts[r["id"]] = {
                    "title": r["title"],
                    "text": (getattr(first, "message", "") or "")[:6000] if first else "",
                }
            except Exception as e:  # noqa: BLE001
                texts[r["id"]] = {"title": r["title"], "error": str(e)}
        out["topic_texts"] = texts
    except Exception:  # noqa: BLE001
        out["topics_error"] = traceback.format_exc()

    write_json(OUT / "research.json", out)
    lines = ["# Research", "", "## Scored public notebooks", ""]
    for d in out["scores"][:60]:
        lines.append(f"- {d['score']:.3f} `{d['ref']}`")
    lines += ["", "## Discussion topics", ""]
    for t in out["topics"]:
        lines.append(f"- [{t.get('votes')}] {t.get('title')} (id {t.get('id')})")
    for tid, t in (out.get("topic_texts") or {}).items():
        lines += ["", f"### {t.get('title')}", "", (t.get("text") or t.get("error") or "")[:4000]]
    (REPORTS / "research.md").write_text("\n".join(lines))
    log("wrote reports/research.md")
    return {}



def kernel_version(ref, retries=3):
    """Current version number of a kernel, from GET /kernels/pull (v1 REST)."""
    import time as _t

    for i in range(retries):
        try:
            r = kaggle_api_get(f"/kernels/pull/{ref}")
            if r.status_code == 200:
                m = r.headers.get("content-disposition", "")
                mm = re.search(r"version(\d+)", m)
                if mm:
                    return int(mm.group(1))
        except Exception as e:  # noqa: BLE001
            log(f"version probe failed: {e}")
        _t.sleep(15 * (i + 1))
    return None


def kernel_state(ref, retries=2):
    """Best-effort latest-run state string for a kernel."""
    import time as _t

    for i in range(retries):
        try:
            r = kaggle_api_get(f"/kernels/status/{ref}")
            if r.status_code == 200:
                return r.text[:500]
        except Exception:  # noqa: BLE001
            pass
        _t.sleep(10)
    return ""


def _kernel_status(ref, timeout=120):
    rc, out = run(["kaggle", "kernels", "status", ref], timeout=timeout)
    return out


def wait_for_kernel(ref, max_minutes=60, poll_s=120):
    """Poll `kernels status` until the latest version finishes. Returns the final status text."""
    import time as _t

    deadline = _t.time() + max_minutes * 60
    last = ""
    while _t.time() < deadline:
        txt = kernel_state(ref) or _kernel_status(ref)
        low = txt.lower()
        last = txt
        log(f"status: {txt.strip()[-300:]}")
        if any(k in low for k in ("complete", "success", "error", "fail", "cancel")):
            return txt
        _t.sleep(poll_s)
    return last or "timeout"


def mode_push(args):
    """Push notebooks/<name>/ to Kaggle, optionally wait and submit a version."""
    p = argparse.ArgumentParser()
    p.add_argument("--dir", required=True)
    p.add_argument("--submit", action="store_true")
    p.add_argument("--wait", type=int, default=0, help="minutes to wait for the run to finish")
    p.add_argument("--version", default=None)
    p.add_argument("--message", default="gga agent")
    p.add_argument("--no-run", dest="run", action="store_false", default=True)
    p.add_argument("--push-retries", type=int, default=6)
    p.add_argument("--retry-wait", type=int, default=150)
    ns = p.parse_args(shlex.split(args) if isinstance(args, str) else args)

    d = ROOT / ns.dir
    meta_path = d / "kernel-metadata.json"
    if not meta_path.exists():
        raise SystemExit(f"missing {meta_path}")
    meta = json.loads(meta_path.read_text())
    ref = meta["id"]
    cmd = ["kaggle", "kernels", "push", "-p", str(d)]
    if not ns.run:
        cmd.append("--no-run")
    import time as _t

    rc, out = 1, ""
    for attempt in range(ns.push_retries):
        rc, out = run(cmd, timeout=1800)
        if rc == 0 and "session count" not in out.lower():
            break
        log(f"push attempt {attempt + 1}/{ns.push_retries} did not start a session; retrying")
        _t.sleep(ns.retry_wait)
    result = {"dir": ns.dir, "ref": ref, "push_rc": rc, "push_tail": out[-2000:], "submitted": None}
    if rc != 0:
        write_json(OUT / "push_result.json", result)
        return result

    status = ""
    if ns.wait:
        status = wait_for_kernel(ref, max_minutes=ns.wait)
        result["status"] = status[-1500:]
        # keep the run log next to the notebook (small text, useful for debugging)
        try:
            rc2, logs = run(["kaggle", "kernels", "logs", ref], timeout=300)
            (d / "run_log.txt").write_text(logs[:400000])
            result["log_chars"] = len(logs)
        except Exception as e:  # noqa: BLE001
            result["log_error"] = str(e)

    if ns.submit:
        version = ns.version or kernel_version(ref)
        result["version"] = version
        if not version:
            result["submit_error"] = "could not determine kernel version"
        else:
            cmd2 = ["kaggle", "competitions", "submit", COMP, "-k", ref, "-m", ns.message, "-v", str(version)]
            rc3, out3 = run(cmd2, timeout=3600)
            result["submit_rc"] = rc3
            result["submit_tail"] = out3[-2000:]
    write_json(OUT / "push_result.json", result)
    return result


def mode_submit(args):
    p = argparse.ArgumentParser()
    p.add_argument("--kernel", required=True)
    p.add_argument("--message", default="gga agent")
    p.add_argument("--version", default=None)
    ns = p.parse_args(shlex.split(args) if isinstance(args, str) else args)
    cmd = ["kaggle", "competitions", "submit", COMP, "-k", ns.kernel, "-m", ns.message]
    if ns.version:
        cmd += ["-v", str(ns.version)]
    rc, out = run(cmd, timeout=3600)
    write_json(OUT / "submit.json", {"kernel": ns.kernel, "rc": rc, "out": out[-3000:]})
    return {"rc": rc}



def mode_submissions(args):
    """Poll our submissions; writes out/submissions.json + reports/submissions.md."""
    p = argparse.ArgumentParser()
    p.add_argument("--watch", type=int, default=0, help="minutes to poll for pending scores")
    p.add_argument("--interval", type=int, default=180)
    ns = p.parse_args(shlex.split(args) if isinstance(args, str) else args)
    import time as _t

    deadline = _t.time() + ns.watch * 60
    rows = []
    while True:
        a = api()
        subs = a.competition_submissions(COMP) or []
        rows = []
        for s in subs:
            rows.append({
                "ref": str(getattr(s, "ref", "")),
                "file": str(getattr(s, "file_name", "")),
                "date": str(getattr(s, "date", "")),
                "status": str(getattr(s, "status", "")),
                "public": str(getattr(s, "public_score", "")),
                "private": str(getattr(s, "private_score", "")),
                "error": str(getattr(s, "error_description", ""))[:300],
                "desc": str(getattr(s, "description", ""))[:160],
            })
        write_json(OUT / "submissions.json", rows)
        pending = [r for r in rows if r["public"] in ("", "None", "nan")]
        log(f"{len(rows)} submissions, {len(pending)} without a score yet")
        if not pending or _t.time() > deadline or ns.watch == 0:
            break
        _t.sleep(ns.interval)
    lines = ["# Submissions (newest first)", "", "| date | public | status | kernel/desc |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['date'][:19]} | {r['public']} | {r['status']} | {r['desc'] or r['file']} |")
    (REPORTS / "submissions.md").write_text("\n".join(lines) + "\n")
    try:
        lim = a.competition_get_submission_limits(COMP)
        write_json(OUT / "limits.json", str(lim))
    except Exception:  # noqa: BLE001
        pass
    return {"n": len(rows)}



def mode_mine(args):
    """Why can't we push/submit? Check existence, version and listing quota."""
    p = argparse.ArgumentParser()
    p.add_argument("--ref", default=None)
    ns = p.parse_args(shlex.split(args) if isinstance(args, str) else args)
    out = {}
    if ns.ref:
        r = kaggle_api_get(f"/kernels/pull/{ns.ref}")
        out["pull_status"] = r.status_code
        out["pull_disposition"] = r.headers.get("content-disposition", "")
        out["version"] = kernel_version(ns.ref)
        out["state"] = kernel_state(ns.ref)
        r2 = kaggle_api_get(f"/kernels/list", {"mine": "true", "pageSize": 20})
        out["list_status"] = r2.status_code
        out["list_body"] = r2.text[:1500]
        r3 = kaggle_api_get(f"/competitions/list")
        out["quota_probe"] = r3.status_code
    write_json(OUT / "mine.json", out)
    return out


MODES = {
    "doctor": mode_doctor,
    "research": mode_research,
    "probe": mode_probe,
    "collect": mode_collect,
    "analyze": mode_analyze,
    "push": mode_push,
    "submit": mode_submit,
    "submissions": mode_submissions,
    "mine": mode_mine,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=sorted(MODES))
    ap.add_argument("--args", default="")
    ns = ap.parse_args()
    log(f"mode={ns.mode} args={ns.args!r}")
    try:
        MODES[ns.mode](ns.args)
    except Exception:
        traceback.print_exc()
        write_json(OUT / "error.json", {"mode": ns.mode, "traceback": traceback.format_exc()})
        sys.exit(1)


if __name__ == "__main__":
    main()
