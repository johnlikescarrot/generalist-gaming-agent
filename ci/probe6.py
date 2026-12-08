import json, pathlib, re, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

# username
for u in ["https://www.kaggle.com/api/v1/users/list?userName=",
          "https://www.kaggle.com/api/v1/kernels/list?group=profile&pageSize=5",
          "https://www.kaggle.com/api/i/users.UsersApiService/GetCurrentUser"]:
    st, b = call(u)
    print(u, "->", st, b[:300])

# metadata deps summary for fetched entries
for d in sorted(pathlib.Path("entries").glob("top_*")):
    m = d / "metadata.json"
    if not m.exists(): continue
    md = json.loads(m.read_text())
    print("\n==", d.name)
    for k in ("enableGpu","machineShape","enableInternet","dockerImageNullable","currentVersionNumberNullable"):
        print("  ", k, md.get(k))
    for k in ("competitionDataSources","datasetDataSources","kernelDataSources","modelDataSources"):
        v = md.get(k) or md.get(k+"Nullable")
        print("  ", k, v)
