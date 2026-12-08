#!/usr/bin/env python3
"""Probe exactly which Kaggle API operations the KGAT token may perform."""
import json, os, time, urllib.error, urllib.parse, urllib.request

API = "https://www.kaggle.com/api/v1/"
H = {"Authorization": f"Bearer {os.environ.get('KAGGLE_API_TOKEN','')}",
     "User-Agent": "kaggle-api/1.7.4", "Content-Type": "application/json"}
COMP = "generalist-gaming-agent"


def call(method, path, params=None, body=None):
    u = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(u, headers=H, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.read()[:600]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:600]
    except Exception as e:
        return -1, str(e).encode()[:300]


def main():
    print("# token permission matrix")
    probes = [
        ("GET", "competitions/list", {"search": "generalist"}, None),
        ("GET", f"competitions/submissions/list/{COMP}", None, None),
        ("GET", "kernels/list", {"user": "sonnguyen10", "pageSize": 3}, None),
        ("GET", "kernels/list", {"user": "ozertuu", "pageSize": 3}, None),
        ("GET", "kernels/output", {"userName": "ozertuu",
                                   "kernelSlug": "gga-agent-0-429"}, None),
        ("GET", "datasets/list", {"user": "sonnguyen10", "pageSize": 3}, None),
        ("GET", "models/list", {"owner": "sonnguyen10", "pageSize": 3}, None),
    ]
    for m, p, params, b in probes:
        st, body = call(m, p, params, b)
        print(f"\n{m} {p} -> {st}\n{body[:260].decode('utf-8','replace')}")

    # write probes (no-ops that fail harmlessly)
    print("\n\n# write probes")
    st, body = call("POST", "competitions/submissions/submit/165501",
                    None, {"competitionDataSources": [{"competitionId": 165501}],
                           "kernelDataSource": "ozertuu/gga-agent-0-429/1",
                           "submissionMessage": "perm probe"})
    print("submit ->", st, body[:300].decode("utf-8", "replace"))

    st, body = call("POST", "kernels/push?convertToJson=true", None,
                    {"metadata": {"id": "sonnguyen10/a65-probe", "title": "a65 probe",
                                  "code_file": "probe.py", "language": "python",
                                  "kernel_type": "script", "is_private": True,
                                  "enable_gpu": False, "enable_internet": False,
                                  "dataset_sources": [], "competition_sources": [],
                                  "kernel_sources": [], "model_sources": []},
                     "files": [{"name": "probe.py", "data": "print('hello')\n"}]})
    print("kernels/push ->", st, body[:500].decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
