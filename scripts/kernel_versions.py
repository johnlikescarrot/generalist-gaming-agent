#!/usr/bin/env python3
"""List versions of a kernel and their status/score, via the v1 API + internal API."""
import json, os, sys, urllib.parse, urllib.request, urllib.error

API = "https://www.kaggle.com/api/v1/"
H = {"Authorization": f"Bearer {os.environ['KAGGLE_API_TOKEN']}", "User-Agent": "kaggle-api/1.7.4",
     "Content-Type": "application/json"}


def get(path, params=None):
    u = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=180) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode()


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else "ozertuu/gga-agent-0-429"
    owner, slug = ref.split("/", 1)
    # v1: the kernel list for the owner carries currentVersionNumber
    st, body = get("kernels/list", {"user": owner, "pageSize": 100})
    print("kernels/list ->", st, len(body))
    try:
        rows = json.loads(body)
    except Exception:
        rows = []
    for k in rows:
        if isinstance(k, dict) and str(k.get("ref", "")).endswith(slug):
            print("MATCH:", json.dumps({kk: k.get(kk) for kk in
                  ("ref", "title", "currentVersionNumber", "lastRunTime", "totalVotes",
                   "enableGpu", "enableInternet", "machineShape")}, indent=1))
    # kernel versions endpoint
    st, body = get("kernels/list", {"user": owner, "pageSize": 100, "sortBy": "dateCreated"})
    # output listing gives per-version files
    st2, b2 = get("kernels/output", {"userName": owner, "kernelSlug": slug})
    print("kernels/output ->", st2, len(b2))
    try:
        d = json.loads(b2)
        print("output keys:", list(d)[:10])
        print("files:", json.dumps(d.get("files"))[:800])
    except Exception:
        print(b2[:400])


if __name__ == "__main__":
    main()
