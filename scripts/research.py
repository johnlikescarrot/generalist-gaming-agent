#!/usr/bin/env python3
"""Self-contained Kaggle/GGA research harness.

Design constraints this file solves:
  * The sandbox cannot reach Kaggle, and Actions logs are unreadable from the
    sandbox. Everything we learn must be written into a file we commit.
  * The repo is shared with parallel agents, so commits must be append-only
    (new files only, never edits to files another process may own).
  * Runs may be cancelled mid-way, so every chunk of work publishes its own
    self-contained report immediately.

Usage:  python3 scripts/research.py <command> [args...]
Commands:
  list [N]              list competition kernels, write reports/rcpt_list.md
  lb                    leaderboard json -> reports/rcpt_lb.md
  pull <ref> [ref...]   download kernel sources -> harvest/... + report
  out <ref>             kernel output files (logs) -> reports/rcpt_out.md
  cfg <ref>             kernel metadata (gpu/internet/datasets) -> report
  token                 token capability probe
  push                  push our notebook candidate
  submit [version]      submit a candidate version
  subs                  my submissions + their scores
"""
from __future__ import annotations

import base64
import datetime
import io
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

API = "https://www.kaggle.com/api/v1/"
INTERNAL = "https://www.kaggle.com/api/i/"
COMP = "generalist-gaming-agent"
COMP_ID = 165501
ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


# --------------------------------------------------------------------- helpers
def tok() -> str:
    t = os.environ.get("KAGGLE_API_TOKEN", "")
    if not t:
        raise SystemExit("KAGGLE_API_TOKEN missing")
    return t


def headers() -> dict:
    return {"Authorization": f"Bearer {tok()}", "User-Agent": "kaggle-api/1.7.4",
            "Content-Type": "application/json"}


def req(url: str, data: bytes | None = None, method: str | None = None,
        retries: int = 3) -> tuple[int, bytes]:
    last = (-1, b"")
    for a in range(retries):
        r = urllib.request.Request(url, headers=headers(), data=data,
                                   method=method or ("POST" if data else "GET"))
        try:
            with urllib.request.urlopen(r, timeout=240) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            last = (e.code, body)
            if e.code in (429, 500, 502, 503) and a < retries - 1:
                time.sleep(3 * 2 ** a)
                continue
            return last
        except Exception as e:  # noqa: BLE001
            last = (-1, str(e).encode())
            time.sleep(2 * 2 ** a)
    return last


def get(path: str, params: dict | None = None) -> tuple[int, bytes]:
    u = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    return req(u)


def post(path: str, payload: dict) -> tuple[int, bytes]:
    return req(API + path, json.dumps(payload).encode(), "POST")


def ipost(path: str, payload: dict) -> tuple[int, bytes]:
    return req(INTERNAL + path, json.dumps(payload).encode(), "POST")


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


def report(name: str, lines: list[str]) -> pathlib.Path:
    REPORTS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%H%M%S")
    p = REPORTS / f"rcpt_{name}_{stamp}.md"
    p.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return p


def brief(obj, n=1200) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, indent=1, default=str)
    return s[:n]


# ------------------------------------------------------------------ commands
def cmd_list(n: int = 30) -> int:
    """List competition kernels. Try several avenues, report all."""
    lines = [f"# list {datetime.datetime.now(datetime.timezone.utc).isoformat()}", ""]

    st, body = get("kernels/list", {"competition": COMP, "sortBy": "scoreDescending",
                                    "pageSize": n, "page": 1})
    lines.append(f"## v1 scoreDescending -> {st} ({len(body)}B)")
    d = js(body, None)
    rows = []
    if isinstance(d, list):
        for i, k in enumerate(d):
            if isinstance(k, dict):
                rows.append({"i": i + 1, "ref": k.get("ref") or
                             f"{k.get('author')}/{k.get('slug')}",
                             "title": k.get("title"), "votes": k.get("totalVotes"),
                             "last": k.get("lastRunTime")})
        lines.append(brief(rows, 6000))
    else:
        lines.append(brief(body.decode("utf-8", "replace"), 800))

    # internal proto API variants
    variants = [
        {"competitionId": COMP_ID, "sortBy": "SCORE_DESC", "pageSize": n,
         "kernelFilterCriteria": {"listRequest": {"competitionId": COMP_ID,
                                                  "sortBy": "SCORE_DESC", "pageSize": n}}},
        {"kernelFilterCriteria": {"listRequest": {"competitionId": COMP_ID,
                                                  "sortBy": "SCORE_DESC", "pageSize": n}}},
        {"listRequest": {"competitionId": COMP_ID, "sortBy": "SCORE_DESC", "pageSize": n}},
    ]
    for v in variants:
        st, body = ipost("kernels.KernelsService/ListKernels", v)
        lines.append(f"\n## internal {list(v)} -> {st} ({len(body)}B)")
        lines.append(brief(body.decode("utf-8", "replace"), 2500))
        if st == 200:
            break

    st, body = get(f"competitions/{COMP}/leaderboard/view")
    lines.append(f"\n## leaderboard/view -> {st} ({len(body)}B)")
    lines.append(brief(body.decode("utf-8", "replace"), 1500))

    pathlib.Path(ROOT / "harvest").mkdir(exist_ok=True)
    (ROOT / "harvest" / "list_raw.json").write_text(brief(d, 3_000_000))
    report("list", lines)
    return 0


def cmd_lb() -> int:
    st, body = get(f"competitions/{COMP}/leaderboard/view")
    lb = js(body, {})
    lines = [f"# leaderboard {st}", brief(lb, 4000)]
    subs = (lb or {}).get("submissions") or []
    lines.append(f"n={len(subs)}")
    if subs:
        (ROOT / "harvest").mkdir(exist_ok=True)
        (ROOT / "harvest" / "lb.json").write_text(json.dumps(subs, indent=1))
    report("lb", lines)
    return 0


def cmd_pull(refs: list[str]) -> int:
    lines = [f"# pull {refs}"]
    for ref in refs:
        owner, slug = ref.split("/", 1)
        st, body = get("kernels/pull", {"userName": owner, "kernelSlug": slug})
        lines.append(f"\n## {ref} -> {st} ({len(body)}B)")
        if st != 200:
            lines.append(brief(body.decode("utf-8", "replace"), 600))
            continue
        d = js(body, {})
        files = d.get("files") or []
        ddir = ROOT / "harvest" / "kernels" / ref.replace("/", "__")
        ddir.mkdir(parents=True, exist_ok=True)
        tot = 0
        for f in files:
            name = (f.get("name") or "f").lstrip("/")
            content = f.get("content") or ""
            tot += len(content)
            p = ddir / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
        meta = {k: v for k, v in d.items() if k != "files"}
        meta["files"] = [{"name": f.get("name"), "bytes": len(f.get("content") or "")}
                         for f in files]
        (ddir / "_meta.json").write_text(json.dumps(meta, indent=1, default=str))
        lines.append(f"files={len(files)} bytes={tot}")
        lines.append("  " + ", ".join(f"{f.get('name')}({len(f.get('content') or '')})"
                                      for f in files)[:1500])
        lines.append("meta: " + brief({k: meta.get(k) for k in
                                       ("kernelId", "enableGpu", "enableInternet",
                                        "enableTpu", "title", "language", "dockerImageUrl",
                                        "dockerImage", "machineShape")}, 700))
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
        logj = d.get("log") or "[]"
        try:
            entries = json.loads(logj)
            text = "".join(e.get("data", "") for e in entries if isinstance(e, dict))
        except Exception:  # noqa: BLE001
            text = str(logj)
        lines.append(f"log_chars={len(text)}")
        lines.append("```\n" + text[-12000:] + "\n```")
        files = d.get("files") or []
        lines.append("files: " + brief([f.get("name") for f in files], 1200))
    else:
        lines.append(brief(body.decode("utf-8", "replace"), 600))
    report("out", lines)
    return 0


def cmd_cfg(ref: str) -> int:
    owner, slug = ref.split("/", 1)
    out = [f"# cfg {ref}"]
    for path, params in [
        ("kernels/pull", {"userName": owner, "kernelSlug": slug}),
        ("kernels/list", {"user": owner, "pageSize": 50}),
    ]:
        st, body = get(path, params)
        out.append(f"\n## {path} -> {st}")
        d = js(body, None)
        if path == "kernels/pull" and isinstance(d, dict):
            out.append(brief({k: v for k, v in d.items() if k != "files"}, 1500))
        elif isinstance(d, list):
            for k in d:
                if isinstance(k, dict) and k.get("ref", "").endswith(slug):
                    out.append(brief(k, 1500))
    report("cfg", out)
    return 0


def cmd_token() -> int:
    lines = ["# token capability probe", f"len={len(tok())} prefix={tok()[:5]}"]
    checks = [
        ("whoami", "GET", "https://www.kaggle.com/api/v1/users/me"),
        ("kernels/list(mine)", "GET", API + "kernels/list?user=kaggleuser&pageSize=5"),
        ("competitions/list", "GET", API + "competitions/list?search=generalist"),
        ("submissions", "GET", f"{API}competitions/submissions/list/{COMP}"),
        ("datasets/list(mine)", "GET", API + "datasets/list?user=kaggleuser&pageSize=3"),
    ]
    for name, _, url in checks:
        st, body = req(url)
        lines.append(f"\n## {name} -> {st} ({len(body)}B)\n" +
                     brief(body.decode("utf-8", "replace"), 500))
    report("token", lines)
    return 0


def cmd_subs() -> int:
    st, body = get(f"competitions/submissions/list/{COMP}")
    lines = [f"# my submissions -> {st}"]
    lines.append(brief(body.decode("utf-8", "replace"), 4000))
    report("subs", lines)
    return 0


COMMANDS = {
    "list": cmd_list, "lb": cmd_lb, "pull": cmd_pull, "out": cmd_out,
    "cfg": cmd_cfg, "token": cmd_token, "subs": cmd_subs,
}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    if cmd == "list":
        return cmd_list(int(args[0]) if args else 30)
    fn = COMMANDS.get(cmd)
    if not fn:
        print("unknown", cmd)
        return 2
    if cmd in ("pull",):
        return fn(args)
    if cmd in ("out", "cfg"):
        return fn(args[0])
    return fn()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
