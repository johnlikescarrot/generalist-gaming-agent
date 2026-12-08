import os, json, time, urllib.request, urllib.error

TOK = os.environ["KAGGLE_API_TOKEN"]
HDR = {"Authorization": f"Bearer {TOK}", "User-Agent": "kaggle-api/1.7", "Content-Type": "application/json"}
def call(method, url, data=None, timeout=60):
    req = urllib.request.Request(url, headers=HDR, method=method,
                                 data=json.dumps(data).encode() if data is not None else None)
    t0=time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), time.time()-t0
    except urllib.error.HTTPError as e:
        return e.code, e.read(), time.time()-t0
    except Exception as e:
        return None, f"{type(e).__name__}: {e}".encode(), time.time()-t0

def show(tag, st, b, n=700, dt=0):
    print(f"### {tag} -> {st} {dt:.2f}s")
    print(b[:n].decode("utf-8","replace") if isinstance(b,bytes) else b)

for u in [
  "https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernels?competition=generalist-gaming-agent&sortBy=scoreDescending&pageSize=3",
  "https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernels?competition=generalist-gaming-agent&pageSize=3&sortBy=6",
]:
    st,b,dt = call("GET", u); show(u, st, b, 900, dt); time.sleep(1)

REF="ozertuu/gga-agent-0-429"
for u in [
  f"https://www.kaggle.com/api/v1/kernels/list/{REF}",
  f"https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernelFiles?userName=ozertuu&kernelSlug=gga-agent-0-429",
  f"https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernelSessionOutput?userName=ozertuu&kernelSlug=gga-agent-0-429&pageSize=50",
  f"https://www.kaggle.com/api/v1/kernels/output?userName=ozertuu&kernelSlug=gga-agent-0-429",
  f"https://www.kaggle.com/api/v1/kernels/output/{REF}",
  f"https://www.kaggle.com/api/i/kernels.KernelsApiService/GetKernel?userName=ozertuu&kernelSlug=gga-agent-0-429",
]:
    st,b,dt = call("GET", u); show(u, st, b, 600, dt); time.sleep(2)
