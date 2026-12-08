import os, json, time, urllib.request, urllib.error

TOK = os.environ.get("KAGGLE_API_TOKEN", "")
def get(url, hdrs=None, timeout=30):
    h = {"Authorization": f"Bearer {TOK}", "User-Agent": "Mozilla/5.0 kaggle-api/1.7"}
    if hdrs: h.update(hdrs)
    req = urllib.request.Request(url, headers=h)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, time.time() - t0, body
    except urllib.error.HTTPError as e:
        return e.code, time.time() - t0, e.read()[:500]
    except Exception as e:
        return None, time.time() - t0, f"{type(e).__name__}: {e}".encode()

URLS = [
    "https://www.kaggle.com/api/v1/competitions/list?pageSize=2",
    "https://www.kaggle.com/api/v1/competitions/list?competition=generalist-gaming-agent&pageSize=2",
    "https://www.kaggle.com/api/v1/kernels/list?competition=generalist-gaming-agent&sortBy=scoreDescending&pageSize=5",
    "https://www.kaggle.com/api/i/competitions.CompetitionService/ListCompetitions",
]
for u in URLS:
    st, dt, body = get(u)
    print(f"[{st}] {dt:.2f}s {u}")
    print("   ", body[:400])
print("token len", len(TOK))
