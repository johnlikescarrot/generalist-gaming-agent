#!/usr/bin/env python3
"""Probe exactly which Kaggle API operations the KGAT token may perform.

Key question: read-only? can we push kernels? can we submit?
"""
import json, os, re, urllib.error, urllib.parse, urllib.request

API = "https://www.kaggle.com/api/v1/"
H = {"Authorization": f"Bearer {os.environ.get('KAGGLE_API_TOKEN','')}",
     "User-Agent": "kaggle-api/1.7.4", "Content-Type": "application/json"}
COMP = "generalist-gaming-agent"


def call(method, path, params=None, body=None, raw=None, ctype=None):
    u = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = dict(H)
    if ctype:
        h["Content-Type"] = ctype
    req = urllib.request.Request(u, headers=h, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.read()[:900]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:900]
    except Exception as e:
        return -1, str(e).encode()[:300]


def show(label, st, body):
    print(f"\n### {label} -> {st}")
    print(body.decode("utf-8", "replace")[:700])


def main():
    print("# token permission matrix (v2)")
    # who owns the token? the submissions listing names the user
    st, body = call("GET", f"competitions/submissions/list/{COMP}")
    owner = None
    try:
        d = json.loads(body)
        if d:
            owner = d[0].get("submittedBy")
    except Exception:
        pass
    print("token owner (from submissions):", owner)

    # --- kernel push, script type, correct language field
    meta = {"id": f"{owner or 'kaggleuser'}/a65-probe-script", "title": "a65 probe script",
            "code_file": "probe.py", "language": "python", "kernel_type": "script",
            "is_private": True, "enable_gpu": False, "enable_internet": False,
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [],
            "model_sources": []}
    st, body = call("POST", "kernels/push?convertToJson=true", None,
                    {"metadata": meta,
                     "files": [{"name": "probe.py", "data": "print('a65 probe ok')\n"}]})
    show("kernels/push (script)", st, body)
    pushed = None
    try:
        d = json.loads(body)
        pushed = (d.get("versionNumber"), d.get("ref") or d.get("kernelId"))
    except Exception:
        pass
    print("pushed:", pushed)

    # --- dataset create? (needs datasets.write)
    st, body = call("POST", "datasets/create/version/1", None,
                    {"datasetSlug": "a65-probe", "ownerSlug": owner or "kaggleuser",
                     "title": "a65 probe", "subtitle": "", "isPrivate": True,
                     "description": "probe", "files": []})
    show("datasets/create", st, body)

    # --- submission via kernel id (numeric) instead of ref string
    if owner:
        st, body = call("POST", "competitions/submissions/submit/165501", None,
                        {"competitionDataSources": [{"competitionId": 165501}],
                         "kernelDataSource": f"{owner}/a65-probe-script/1",
                         "submissionMessage": "perm probe"})
        show("submit (script kernel)", st, body)

    # --- messages / other write scopes
    st, body = call("GET", "competitions/leaderboard/view", {"competitionName": COMP})
    show("leaderboard/view", st, body)


if __name__ == "__main__":
    main()
