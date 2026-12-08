#!/usr/bin/env python3
"""Self-contained Kaggle/GGA research harness (a65 session).

Constraints this file solves
----------------------------
* The sandbox cannot reach Kaggle; Actions logs are unreadable from the sandbox.
  Everything we learn is therefore echoed as workflow annotations, which ARE
  readable through the public check-runs API.
* The repo is shared with parallel agents: our shared Kaggle token hits 429s, so
  every call retries with long, jittered backoff and the whole task is defensive.

Usage: python3 scripts/research.py <cmd> [args]
  list [N]           competition kernels best-first
  lb                 leaderboard view
  pull <ref>...      download kernel sources
  out <ref>          kernel output/log files
  cfg <ref>          kernel metadata
  token              token capability probe
  push               push pipeline/notebook to Kaggle
  submit [ver]       submit our notebook
  subs               my submissions + scores
"""
from __future__ import annotations

import base64
import datetime
import json
import os
import pathlib
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1/"
INTERNAL = "https://www.kaggle.com/api/i/"
COMP = "generalist-gaming-agent"
COMP_ID = 165501
ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


# --------------------------------------------------------------------- plumbing
def tok() -> str:
    t = os.environ.get("KAGGLE_API_TOKEN", "")
    if not t:
        raise SystemExit("KAGGLE_API_TOKEN missing")
    return t


def headers() -> dict:
    return {"Authorization": f"Bearer {tok()}", "User-Agent": "kaggle-api/1.7.4",
            "Content-Type": "application/json", "Accept": "application/json"}


def req(url: str, data: bytes | None = None, method: str | None = None,
        retries: int = 8) -> tuple[int, bytes]:
    """Request with jittered exponential backoff tuned for Kaggle's 429s."""
    last = (-1, b"")
    for a in range(retries):
        r = urllib.request.Request(url, headers=headers(), data=data,
                                   method=method or ("POST" if data else "GET"))
        try:
            with urllib.request.urlopen(r, timeout=300) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            last = (e.code, body)
            if e.code in (429, 500, 502, 503, 504):
                wait = min(75, 4 * (2 ** a)) + random.uniform(0, 4)
                print(f"  {e.code}; sleep {wait:.0f}s (attempt {a+1}/{retries})", flush=True)
                time.sleep(wait)
                continue
            return last
        except Exception as e:  # noqa: BLE001
            last = (-1, str(e).encode())
            time.sleep(min(40, 3 * 2 ** a))
    return last


def get(path: str, params: dict | None = None, retries: int = 8):
    u = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    return req(u, retries=retries)


def ipost(path: str, payload: dict, retries: int = 3):
    return req(INTERNAL + path, json.dumps(payload).encode(), "POST", retries=retries)


def js(body: bytes, default=None):
    try:
        return json.loads(body)
    except Exception:  # noqa: BLE001
        return default


def setup_cli() -> None:
    d = pathlib.Path.home() / ".kaggle"
    d.mkdir(parents=True, exist_ok=True)
    (d / "kaggle.json").write_text(json.dumps({"username": "kaggleuser", "key": tok()}))
    os.environ.setdefault("KAGGLE_USERNAME", "kaggleuser")
    os.environ.setdefault("KAGGLE_KEY", tok())


def report(name: str, lines: list[str]) -> None:
    REPORTS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%H%M%S")
    p = REPORTS / f"rcpt_{name}_{stamp}.md"
    p.write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def brief(obj, n=1500) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, indent=1, default=str)
    return s[:n]


# ------------------------------------------------------------------ entry lists
def kernel_row(k: dict) -> dict:
    return {
        "ref": k.get("ref") or f"{k.get('authorRef') or k.get('author')}/{k.get('slug')}",
        "title": k.get("title"),
        "votes": k.get("totalVotes") or k.get("voteCount"),
        "last": k.get("lastRunTime") or k.get("lastRunTimeNullable"),
        "gpu": k.get("enableGpu"), "internet": k.get("enableInternet"),
        "score": k.get("score") or k.get("publicScore"),
    }


def fetch_list(sort_by: str, page_size: int = 50, page: int = 1, verbose=True):
    st, body = get("kernels/list", {"competition": COMP, "sortBy": sort_by,
                                    "pageSize": page_size, "page": page})
    d = js(body, None)
    if verbose:
        print(f"  sortBy={sort_by} page={page} -> {st} n={len(d) if isinstance(d, list) else '?'}")
    return st, d


def collect(sort_by: str, min_rows: int = 30) -> list[dict]:
    rows: list[dict] = []
    seen = set()
    for page in (1, 2, 3):
        st, d = fetch_list(sort_by, 50, page)
        if not isinstance(d, list) or not d:
            break
        for k in d:
            if isinstance(k, dict) and k.get("ref") and k["ref"] not in seen:
                seen.add(k["ref"])
                rows.append(kernel_row(k))
        if len(rows) >= min_rows or len(d) < 50:
            break
    return rows


# -------------------------------------------------------------------- commands
def cmd_list(n: int = 30) -> int:
    lines = [f"# kernels list {datetime.datetime.now(datetime.timezone.utc).isoformat()}"]
    all_rows: dict[str, dict] = {}

    for sort_by in ("scoreDescending", "voteCount", "dateCreated"):
        rows = collect(sort_by)
        lines.append(f"\n## sortBy={sort_by}: {len(rows)} rows")
        if rows:
            lines.append(brief(rows[:20], 4000))
        for r in rows:
            all_rows.setdefault(r["ref"], r).update(
                {k: v for k, v in r.items() if v is not None})

    # rank best-first: prefer rows that came back from scoreDescending
    ordered = list(all_rows.values())
    ordered.sort(key=lambda r: (-(r.get("votes") or 0), str(r.get("last") or "")))
    (ROOT / "harvest").mkdir(exist_ok=True)
    (ROOT / "harvest" / "kernels_a65.json").write_text(json.dumps(ordered, indent=1, default=str)[:3_000_000])
    lines.append(f"\n## TOTALS: {len(ordered)} unique kernels")
    for i, r in enumerate(ordered[:40], 1):
        lines.append(f"{i:2d}. {r['ref']} votes={r.get('votes')} gpu={r.get('gpu')} "
                     f"score={r.get('score')} | {r.get('title')}")
    report("list", lines)
    return 0


def _decode_blob(blob: dict) -> bytes:
    for key in ("source", "content", "data", "bytes", "archive", "blob", "payload"):
        v = blob.get(key)
        if isinstance(v, str) and v:
            try:
                return base64.b64decode(v)
            except Exception:  # noqa: BLE001
                return v.encode()
        if isinstance(v, (bytes, bytearray)):
            return bytes(v)
    return b""


def _extract_archive(data: bytes, dest: pathlib.Path) -> list[str]:
    """Try tar(.gz/.bz2/.xz)/zip extraction; fall back to a raw single file."""
    import io, tarfile, zipfile
    dest.mkdir(parents=True, exist_ok=True)
    names: list[str] = []
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as tf:
            for m in tf.getmembers():
                if m.isfile():
                    f = tf.extractfile(m)
                    if f is None:
                        continue
                    p = dest / m.name.lstrip("./")
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(f.read())
                    names.append(m.name)
            if names:
                return names
    except Exception:  # noqa: BLE001
        pass
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for n in zf.namelist():
                p = dest / n.lstrip("/")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(zf.read(n))
                names.append(n)
            if names:
                return names
    except Exception:  # noqa: BLE001
        pass
    # plain text: either a files-manifest JSON or a notebook/script source
    try:
        txt = data.decode("utf-8")
    except Exception:  # noqa: BLE001
        (dest / "payload.bin").write_bytes(data)
        return ["payload.bin"]

    obj = None
    if txt.lstrip()[:1] == "{":
        try:
            obj = json.loads(txt)
        except Exception:  # noqa: BLE001
            obj = None
    if isinstance(obj, dict):
        fl = obj.get("files")
        if isinstance(fl, list):
            for f in fl:
                if not isinstance(f, dict):
                    continue
                n = (f.get("name") or "f").lstrip("/")
                p = dest / n
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(f.get("content") or "")
                names.append(n)
            if names:
                return names
        if obj.get("cells"):
            (dest / "notebook.ipynb").write_text(txt)
            names.append("notebook.ipynb")
            # flatten code cells to an easily greppable script
            code = []
            for c in obj.get("cells", []):
                if c.get("cell_type") == "code":
                    src = c.get("source")
                    code.append("".join(src) if isinstance(src, list) else (src or ""))
            (dest / "code.py").write_text("\n\n# ---- cell ----\n".join(code))
            names.append("code.py")
            return names
    (dest / "source.txt").write_text(txt)
    return ["source.txt"] + names


def cmd_pull(refs: list[str]) -> int:
    lines = [f"# pull {refs}"]
    for ref in refs:
        owner, slug = ref.split("/", 1)
        st, body = get("kernels/pull", {"userName": owner, "kernelSlug": slug})
        lines.append(f"\n## {ref} -> {st} ({len(body)}B)")
        if st != 200:
            lines.append(brief(body.decode("utf-8", "replace"), 400))
            continue
        d = js(body, {})
        meta = d.get("metadata") or {}
        blob = d.get("blob") or {}
        lines.append("blob keys: " + brief(list(blob), 300))
        data = _decode_blob(blob)
        lines.append(f"decoded {len(data)}B; magic={data[:8]!r}")
        ddir = ROOT / "harvest" / "kernels" / ref.replace("/", "__")
        names = _extract_archive(data, ddir)
        (ddir / "_meta.json").write_text(json.dumps(meta, indent=1, default=str)[:200_000])
        lines.append(f"files={len(names)}: " + brief(names, 900))
        lines.append("meta: " + brief({k: meta.get(k) for k in
                                       ("title", "enableGpu", "enableGpuNullable",
                                        "enableInternet", "language", "kernelType",
                                        "dockerImage", "machineShape", "totalVotes")}, 600))
    report("pull", lines)
    return 0


def cmd_out(ref: str) -> int:
    owner, slug = ref.split("/", 1)
    st, body = get("kernels/output", {"userName": owner, "kernelSlug": slug})
    lines = [f"# output {ref} -> {st} ({len(body)}B)"]
    if st == 200:
        d = js(body, {})
        (ROOT / "harvest" / "outputs").mkdir(parents=True, exist_ok=True)
        (ROOT / "harvest" / "outputs" / f"{ref.replace('/','__')}.json").write_text(
            json.dumps(d, indent=1, default=str)[:3_000_000])
        try:
            entries = json.loads(d.get("log") or "[]")
            text = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
        except Exception:  # noqa: BLE001
            text = str(d.get("log"))
        lines.append(f"log_chars={len(text)}")
        lines.append("```\n" + text[-15000:] + "\n```")
        lines.append("files: " + brief([f.get("name") for f in (d.get("files") or [])], 1000))
    else:
        lines.append(brief(body.decode("utf-8", "replace"), 500))
    report("out", lines)
    return 0


def cmd_cfg(ref: str) -> int:
    owner, slug = ref.split("/", 1)
    out = [f"# cfg {ref}"]
    st, body = get("kernels/list", {"user": owner, "pageSize": 100})
    d = js(body, [])
    out.append(f"list -> {st} n={len(d) if isinstance(d, list) else '?'}")
    if isinstance(d, list):
        for k in d:
            if isinstance(k, dict) and slug in str(k.get("ref", "")):
                out.append(brief(k, 2000))
    report("cfg", out)
    return 0


def cmd_lb() -> int:
    st, body = get(f"competitions/{COMP}/leaderboard/view")
    lb = js(body, {})
    subs = (lb or {}).get("submissions") or []
    lines = [f"# leaderboard -> {st}", f"n={len(subs)}", brief(lb, 5000)]
    if subs:
        (ROOT / "harvest").mkdir(exist_ok=True)
        (ROOT / "harvest" / "lb.json").write_text(json.dumps(subs, indent=1)[:2_000_000])
    report("lb", lines)
    return 0


def cmd_token() -> int:
    lines = [f"# token probe len={len(tok())}"]
    for name, url in [
        ("users/me", "https://www.kaggle.com/api/v1/users/me"),
        ("my_kernels", API + "kernels/list?user=kaggleuser&pageSize=5"),
        ("comp_list", API + "competitions/list?search=generalist"),
        ("my_subs", API + f"competitions/submissions/list/{COMP}"),
        ("my_datasets", API + "datasets/list?user=kaggleuser&pageSize=3"),
    ]:
        st, body = req(url, retries=3)
        lines.append(f"\n## {name} -> {st} ({len(body)}B)\n" + brief(body.decode("utf-8", "replace"), 700))
    report("token", lines)
    return 0


def cmd_subs() -> int:
    st, body = get(f"competitions/submissions/list/{COMP}")
    report("subs", [f"# my submissions -> {st}", brief(body.decode("utf-8", "replace"), 5000)])
    return 0


def _kernel_ops(*args: str) -> int:
    import subprocess
    cmd = [sys.executable, str(ROOT / "scripts" / "kernel_ops.py"), *args]
    print("RUN:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode


def cmd_push(dirname: str = "submissions/a65-cognita") -> int:
    import subprocess
    cmd = [sys.executable, str(ROOT / "scripts" / "kaggle_push.py"), dirname]
    print("RUN:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode


def cmd_whoami() -> int:
    return _kernel_ops("whoami")


def cmd_submit(version: str = "") -> int:
    # resolve our kernel ref from the metadata file
    meta = ROOT / "submissions" / "a65-cognita" / "kernel-metadata.json"
    ref = "kaggleuser/gga-a65-cognita"
    if meta.exists():
        try:
            ref = json.loads(meta.read_text()).get("id", ref)
        except Exception:
            pass
    if not version:
        st, body = get("kernels/list", {"user": ref.split("/")[0], "pageSize": 100})
        d = js(body, []) or []
        best = 0
        for k in d if isinstance(d, list) else []:
            if isinstance(k, dict) and str(k.get("ref", "")).endswith(ref.split("/")[-1]):
                best = max(best, int(k.get("currentVersionNumber") or 0))
        version = str(best or 1)
        print("resolved version:", version, "for", ref)
    return _kernel_ops("submit", ref, str(version), "A65 Cognita")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    if cmd == "list":
        return cmd_list(int(args[0]) if args else 30)
    if cmd == "pull":
        return cmd_pull(args)
    if cmd == "out":
        return cmd_out(args[0])
    if cmd == "cfg":
        return cmd_cfg(args[0])
    if cmd == "push":
        return cmd_push(args[0] if args else "submissions/a65-cognita")
    if cmd == "whoami":
        return cmd_whoami()
    if cmd == "submit":
        return cmd_submit(args[0] if args else "")
    if cmd == "gpupush":
        import subprocess
        d = args[0] if args else "submissions/a65-cognita"
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "gpu_slots.py"), d],
                              cwd=ROOT).returncode
    if cmd == "running":
        import subprocess
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "running_kernels.py")],
                              cwd=ROOT).returncode
    if cmd == "final":
        import subprocess
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "final_status.py")],
                              cwd=ROOT).returncode
    if cmd == "kops-cli2":
        import subprocess
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "cli_submit.py")],
                              cwd=ROOT).returncode
    if cmd == "kops-cli":
        import subprocess
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "cli_probe.py")],
                              cwd=ROOT).returncode
    if cmd == "kops":
        if not args:
            import subprocess
            return subprocess.run([sys.executable, str(ROOT / "scripts" / "token_matrix.py")],
                                  cwd=ROOT).returncode
        return _kernel_ops(*args)
    fn = {"lb": cmd_lb, "token": cmd_token, "subs": cmd_subs}.get(cmd)
    if not fn:
        print("unknown", cmd)
        return 2
    return fn()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
