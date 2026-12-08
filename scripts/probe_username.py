#!/usr/bin/env python3
"""Probe the Kaggle account identity for KAGGLE_API_TOKEN. Writes
submissions/v1/probe_result.json with raw diagnostics (committed back by CI)."""
import json, os, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()
OUT = Path("submissions/v1/probe_result.json")
result = {"probes": []}


def record(name, data):
    result["probes"].append({"name": name, **data})
    print(f"== {name}: {json.dumps(data)[:600]}", flush=True)


def http_get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")[:2000]
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")[:2000]
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return None, f"ERR {e}"


def cli(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=180)
        return {"rc": p.returncode, "stdout_tail": (p.stdout or "")[-2000:], "stderr_tail": (p.stderr or "")[-1000:]}
    except Exception as e:
        return {"error": str(e)}


URLS = [
    "https://www.kaggle.com/api/v1/users/account",
    "https://www.kaggle.com/api/v1/account",
    "https://www.kaggle.com/api/v1/users/me",
    "https://www.kaggle.com/api/v1/kernels/list?mine=true&page=1&page_size=5",
    "https://api.kaggle.com/v1/users.UserService/GetCurrentUser",
    "https://www.kaggle.com/api/i/users.UserService/GetCurrentUser",
    "https://www.kaggle.com/api/v1/competitions/submissions?competitionId=165501",
]
for u in URLS:
    code, body = http_get(u)
    record(u, {"http": code, "body": body})
    time.sleep(5)

for name, args in [
    ("cli kernels list --mine", ["kaggle", "kernels", "list", "--mine", "-v", "--page-size", "10"]),
    ("cli kernels list --user johnlikescarrot", ["kaggle", "kernels", "list", "--user", "johnlikescarrot", "-v", "--page-size", "10"]),
    ("cli kernels status johnlikescarrot/gga-agent", ["kaggle", "kernels", "status", "johnlikescarrot/gga-agent"]),
    ("cli kernels status johnlikescarrot/gga-v1-top10-synthesis", ["kaggle", "kernels", "status", "johnlikescarrot/gga-v1-top10-synthesis"]),
]:
    record(name, cli(args))
    time.sleep(5)

try:
    import kagglesdk
    names = [n for n in dir(kagglesdk) if not n.startswith("_")]
    record("kagglesdk dir", {"names": names[:100]})
    from kagglesdk import KaggleClient
    client = KaggleClient()
    svc = [n for n in dir(client) if not n.startswith("_")]
    record("KaggleClient services", {"names": svc})
    for svc_name in svc:
        try:
            obj = getattr(client, svc_name)
            methods = [n for n in dir(obj) if not n.startswith("_")]
            interesting = [m for m in methods if any(k in m.lower() for k in ("current", "account", "me", "profile", "user"))]
            if interesting:
                record(f"KaggleClient.{svc_name} methods", {"methods": interesting})
        except Exception as e:
            record(f"KaggleClient.{svc_name} err", {"error": str(e)})
except Exception as e:
    record("kagglesdk import", {"error": str(e)})

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, indent=2))
print("DONE probe ->", OUT)
