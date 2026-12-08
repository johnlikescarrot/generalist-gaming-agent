import json, os, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall
TOK = os.environ["KAGGLE_API_TOKEN"]
H = {"Authorization": f"Bearer {TOK}", "Content-Type": "application/json", "User-Agent": "kaggle-api/1.7"}

body = {"fileName": "submission.parquet", "competitionName": "generalist-gaming-agent",
        "submissionDescription": "arena probe", "kernelOwner": "sonnguyen10",
        "kernelSlug": "gga-arena-submission", "kernelVersion": 1}
for url in ["https://api.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
            "https://www.kaggle.com/v1/competitions.CompetitionApiService/CreateCodeSubmission",
            "https://api.kaggle.com/api/v1/competitions/submit"]:
    st, b = call(url, method="POST", data=body, headers=H)
    print("###", url, "->", st); print("   ", b[:400]); time.sleep(2)

# 2. install kaggle sdk and use official client for the code submission
import subprocess
print(subprocess.run(["python3","-m","pip","install","-q","kaggle"],capture_output=True).returncode)
try:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    print("authenticated")
    r = api.competition_submit_code(file_name="submission.parquet", message="arena ci submit",
                                    competition="generalist-gaming-agent",
                                    kernel="sonnguyen10/gga-arena-submission", kernel_version=1)
    print("SUBMIT RESPONSE:", r)
except Exception as e:
    print("sdk submit err", type(e).__name__, str(e)[:600])
