#!/usr/bin/env python3
"""Discover the Kaggle account behind KAGGLE_API_TOKEN.

Tries CLI listings (kernels/datasets/models --mine, competition submissions,
leaderboard --show) plus REST probes. Writes whoami.json (committed back to
the branch by the workflow). Never prints the token.
"""
import json, os, re, subprocess, urllib.request, urllib.error
from pathlib import Path

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
API = "https://www.kaggle.com/api/v1"
OUT = {"probes": {}, "username": None, "refs_seen": []}


def run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 124, f"EXC: {e}"


def rest_get(path, timeout=30):
    req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")[:2000]


def rest_post(path, body, timeout=30):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(),
                                 headers={"Accept": "application/json",
                                          "Content-Type": "application/json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")[:2000]


def harvest(text):
    for m in re.finditer(r"\b([A-Za-z0-9_.-]{2,40})/([A-Za-z0-9_.-]{2,80})\b", text):
        ref = f"{m.group(1)}/{m.group(2)}"
        if ref not in OUT["refs_seen"] and "kaggle" not in m.group(1).lower():
            OUT["refs_seen"].append(ref)


def cli(name, cmd):
    rc, out = run(cmd)
    OUT["probes"][name] = {"rc": rc, "tail": out[-1500:]}
    print(f"--- {name} rc={rc} ---\n{out[-1500:]}")
    if rc == 0:
        harvest(out)


def main():
    if not TOKEN:
        raise SystemExit("KAGGLE_API_TOKEN missing")
    print(f"token present: len={len(TOKEN)} prefix={TOKEN[:7]}...")
    cli("kernels_mine_csv", ["kaggle", "kernels", "list", "--mine", "--page-size", "3", "--csv"])
    cli("kernels_mine_table", ["kaggle", "kernels", "list", "--mine", "--page-size", "3"])
    cli("datasets_mine", ["kaggle", "datasets", "list", "--mine", "--page-size", "3", "--csv"])
    cli("models_mine", ["kaggle", "models", "list", "--mine", "--page-size", "3", "--csv"])
    cli("comp_submissions", ["kaggle", "competitions", "submissions", "generalist-gaming-agent"])
    cli("comp_leaderboard_show", ["kaggle", "competitions", "leaderboard", "generalist-gaming-agent",
                                  "--show", "--csv"])
    for path in ["/competitions/list?search=generalist&page=1",
                 "/kernels/list?page=1&page_size=1"]:
        try:
            st, body = rest_get(path)
            OUT["probes"][f"GET {path}"] = {"status": st, "tail": body[:500]}
            print(f"--- GET {path} -> {st} ---\n{body[:500]}")
        except Exception as e:
            OUT["probes"][f"GET {path}"] = {"error": str(e)[:300]}
            print(f"--- GET {path} ERROR: {e}")
    for body in [{"mine": True, "pageSize": 1}, {"pageSize": 1, "sortBy": "updated"}]:
        try:
            st, data = rest_post("/kernels/list", body)
            OUT["probes"][f"POST /kernels/list {body}"] = {"status": st, "tail": data[:500]}
            print(f"--- POST /kernels/list {body} -> {st} ---\n{data[:500]}")
            harvest(data)
        except Exception as e:
            OUT["probes"][f"POST /kernels/list {body}"] = {"error": str(e)[:300]}
            print(f"--- POST /kernels/list {body} ERROR: {e}")
    # Guess username: most common owner among harvested refs
    owners = {}
    for ref in OUT["refs_seen"]:
        o = ref.split("/")[0]
        owners[o] = owners.get(o, 0) + 1
    if owners:
        OUT["username"] = sorted(owners, key=owners.get, reverse=True)[0]
    print("refs_seen:", OUT["refs_seen"][:20])
    print("username guess:", OUT["username"])
    Path("whoami.json").write_text(json.dumps(OUT, indent=2))
    print("wrote whoami.json")


if __name__ == "__main__":
    main()
