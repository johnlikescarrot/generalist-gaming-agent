import json, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall
COMP = "generalist-gaming-agent"
out = {}
# 1. kernels by the top leaderboard users
users = ["dfranzen", "majkel", "b05204047elias", "keithtyser", "kozykappa", "ozertuu", "kindasomethin"]
for u in users:
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/list?user={u}&pageSize=30&sortBy=scoreDescending")
    print(f"== user {u}: {st} n={len(j) if isinstance(j,list) else j}")
    if isinstance(j, list):
        for k in j[:30]:
            print(f"   {k['ref']:70s} v{k.get('totalVotes'):4d} {k.get('lastRunTime','')[:10]} {k.get('title')!r}")
        out[u] = j
    time.sleep(2)
# 2. more pages of competition kernels by score
allk = []
for p in range(1, 4):
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}&sortBy=scoreDescending&pageSize=50&page={p}")
    print(f"page {p} -> {st} n={len(j) if isinstance(j,list) else j}")
    if isinstance(j, list):
        allk += j
    time.sleep(3)
print("total comp kernels listed:", len(allk))
pathlib.Path("entries").mkdir(exist_ok=True)
pathlib.Path("entries/user_kernels.json").write_text(json.dumps(out, indent=2)[:900000])
pathlib.Path("entries/score_sorted_all.json").write_text(json.dumps(allk, indent=2)[:900000])
for k in allk[:40]:
    print(f"  {k['ref']:70s} v{k.get('totalVotes'):4d} {k.get('title')!r}")
