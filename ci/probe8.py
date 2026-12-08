import json, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

# 1. who owns this token?
st, j = jcall("https://www.kaggle.com/api/v1/kernels/list?pageSize=5&group=profile")
print("profile kernels:", st)
for k in (j or [])[:5]:
    print("  ", k["ref"], "|", k["title"], "| votes", k.get("totalVotes"))

# 2. try SaveKernel with a harmless minimal script (will create a private draft kernel)
text = "print('hello from arena ci')\n"
body = {"id": 0, "slug": "gga-arena-ci-selftest", "newTitle": "GGA Arena CI selftest",
        "text": text, "language": "python", "kernelType": "notebook", "isPrivate": True,
        "enableGpu": False, "enableTpu": False, "enableInternet": False,
        "machineShape": "", "datasetDataSources": [], "kernelDataSources": [],
        "competitionDataSources": ["generalist-gaming-agent"], "modelDataSources": []}
for url in ["https://www.kaggle.com/api/i/kernels.KernelsApiService/SaveKernel",
            "https://www.kaggle.com/api/v1/kernels/push"]:
    st, b = call(url, method="POST", data=body)
    print("###", url, "->", st)
    print("   ", b[:500])
    time.sleep(2)

# 3. competition status / submissions listing
for u in ["https://www.kaggle.com/api/v1/competitions/submissions/list/generalist-gaming-agent",
          "https://www.kaggle.com/api/v1/competitions/list/entered?pageSize=50"]:
    st, b = call(u); print("###", u, "->", st, b[:300]); time.sleep(2)
