import os, json, urllib.request, urllib.error

TOK = os.environ["KAGGLE_API_TOKEN"]
def call(method, url, data=None, timeout=40):
    h = {"Authorization": f"Bearer {TOK}", "User-Agent": "kaggle-api/1.7", "Content-Type": "application/json"}
    req = urllib.request.Request(url, headers=h, method=method,
                                 data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return None, f"{type(e).__name__}: {e}".encode()

def show(tag, st, body, n=600):
    print(f"### {tag} -> {st}")
    print(body[:n].decode("utf-8", "replace") if isinstance(body, bytes) else body)

# 1. top kernels list for the competition, sorted by score
st, b = call("GET", "https://www.kaggle.com/api/v1/kernels/list?competition=generalist-gaming-agent&sortBy=scoreDescending&pageSize=12")
show("kernels/list scoreDescending", st, b, 3000)
try:
    items = json.loads(b)
    print("COUNT", len(items))
    if items:
        print("KEYS", sorted(items[0].keys()))
except Exception as e:
    print("parse err", e)

# 2. whoami
for u in ["https://www.kaggle.com/api/v1/users/view",
          "https://www.kaggle.com/api/i/users.UserService/GetCurrentUser"]:
    st, b = call("GET", u); show(u, st, b, 300)

# 3. metadata for the top kernel
try:
    ref = items[0]["ref"]
    st, b = call("GET", f"https://www.kaggle.com/api/v1/kernels/pull/{ref}")
    show(f"kernels/pull {ref}", st, b, 700)
    j = json.loads(b)
    src = j.get("blob", {}).get("source", "")
    print("SOURCE_LEN", len(src), "keys", sorted(j.keys()))
except Exception as e:
    print("pull err", e)

# 4. competition self status
for u in ["https://www.kaggle.com/api/v1/competitions/list?competitionId=165501",
          "https://www.kaggle.com/api/v1/competitions/submissions/list/generalist-gaming-agent"]:
    st, b = call("GET", u); show(u, st, b, 400)
