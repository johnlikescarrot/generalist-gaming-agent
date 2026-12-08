import json, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall
OWNER, SLUG = "sonnguyen10", "gga-arena-submission"
# session list / active sessions
for u in [f"https://www.kaggle.com/api/v1/kernels/sessions?userName={OWNER}&kernelSlug={SLUG}",
          f"https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernelSessions?userName={OWNER}",
          f"https://www.kaggle.com/api/v1/kernels/list?user={OWNER}&pageSize=20",
          f"https://www.kaggle.com/api/v1/kernels/output?userName={OWNER}&kernelSlug={SLUG}"]:
    st, b = call(u, retries=2, sleep=2)
    print("###", u, "->", st, len(b) if isinstance(b, bytes) else b)
    print("   ", b[:250])
    time.sleep(2)
