"""Poll kernel status, run log, submissions. Bounded time (no infinite retries)."""
import json, os, pathlib, sys, time, urllib.request, urllib.error

TOK = os.environ.get("KAGGLE_API_TOKEN", "")
OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
OUT = pathlib.Path("ci_state"); OUT.mkdir(exist_ok=True)
H = {"Authorization": f"Bearer {TOK}", "User-Agent": "kaggle-api/1.7", "Accept": "application/json"}


def get(url, timeout=30, tries=2):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=H)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and i + 1 < tries:
                time.sleep(3); continue
            return e.code, e.read()[:400]
        except Exception as e:
            if i + 1 < tries:
                time.sleep(2); continue
            return None, f"{type(e).__name__}: {e}".encode()
    return None, b""


def main(what="all"):
    lines = []
    if what in ("all", "status", "log"):
        st, b = get(f"https://www.kaggle.com/api/v1/kernels/status?userName={OWNER}&kernelSlug={SLUG}")
        lines.append(f"kernel status -> {st} {b[:300]!r}")
    if what in ("all", "log"):
        st, b = get(f"https://www.kaggle.com/api/v1/kernels/output?userName={OWNER}&kernelSlug={SLUG}")
        lines.append(f"kernel output -> {st} bytes={len(b)}")
        try:
            j = json.loads(b)
            log = j.get("logNullable") or j.get("log") or ""
            (OUT / "run_log.json").write_text(log if isinstance(log, str) else json.dumps(log))
            entries = json.loads(log) if isinstance(log, str) else log
            txt = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
            (OUT / "run_log.txt").write_text(txt)
            lines.append(f"run log chars={len(txt)}")
            tail = txt.strip().splitlines()[-25:]
            lines += ["  log| " + t for t in tail]
        except Exception as e:
            lines.append(f"log parse: {type(e).__name__} {e} {b[:200]!r}")
    if what in ("all", "subs"):
        st, b = get("https://www.kaggle.com/api/v1/competitions/submissions/list/generalist-gaming-agent")
        lines.append(f"submissions -> {st} {b[:800]!r}")
        try:
            j = json.loads(b); (OUT / "submissions.json").write_text(json.dumps(j, indent=2)[:400000])
        except Exception:
            pass
    txt = "\n".join(lines)
    (OUT / "status.log").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
