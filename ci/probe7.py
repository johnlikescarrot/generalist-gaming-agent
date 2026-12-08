import json, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

tests = [
  ("POST","https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernels",
   {"competition":"generalist-gaming-agent","sortBy":"SCORE_DESCENDING","pageSize":5}),
  ("POST","https://www.kaggle.com/api/i/users.UsersApiService/GetCurrentUser", {}),
  ("POST","https://www.kaggle.com/api/i/kernels.KernelsApiService/ListKernels",
   {"competition":"generalist-gaming-agent","sortBy":"SCORE_DESCENDING","pageSize":5,"group":"EVERYONE"}),
  ("GET","https://www.kaggle.com/api/v1/competitions/list?group=entered&pageSize=3", None),
  ("GET","https://www.kaggle.com/api/v1/kernels/list?pageSize=3&group=profile&user=me", None),
]
for method, url, body in tests:
    st, b = call(url, method=method, data=body)
    print("###", method, url, "->", st)
    print("   ", b[:400])
    time.sleep(2)
