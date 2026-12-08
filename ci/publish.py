"""Push notebook/gga_submission.ipynb to Kaggle as a kernel version (runs the kernel).

Env: KAGGLE_API_TOKEN, OWNER (default sonnguyen10), KERNEL_SLUG, TITLE
Writes ci_state/publish.json with the version number and status.
"""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
TITLE = os.environ.get("TITLE", "GGA Arena Submission")
NBPATH = pathlib.Path(os.environ.get("NB", "notebook/gga_submission.ipynb"))
STATE = pathlib.Path("ci_state"); STATE.mkdir(exist_ok=True)

# Base stack dependencies of the top public entries (dfranzen serving stack + ozertuu SM120 cache).
DATASETS = json.loads(os.environ.get("DATASETS", '["dfranzen/pennyroyal-v253"]'))
KERNELS = json.loads(os.environ.get("KERNELS", '["ozertuu/gga-sglang-cache-builder"]'))
MODELS = json.loads(os.environ.get("MODELS", json.dumps([
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1"])))
COMPETITIONS = json.loads(os.environ.get("COMPETITIONS", '["generalist-gaming-agent"]'))


def main():
    body = {
        "id": 0,
        "slug": SLUG,
        "newTitle": TITLE,
        "text": NBPATH.read_text(),
        "language": "python",
        "kernelType": "notebook",
        "isPrivate": True,
        "enableGpu": True,
        "enableTpu": False,
        "enableInternet": False,
        "machineShape": "NvidiaRtxPro6000",
        "datasetDataSources": DATASETS,
        "kernelDataSources": KERNELS,
        "competitionDataSources": COMPETITIONS,
        "modelDataSources": MODELS,
        "categoryIds": [],
    }
    st, b = call("https://www.kaggle.com/api/v1/kernels/push", method="POST", data=body, timeout=600)
    print("push ->", st)
    try:
        j = json.loads(b)
    except Exception:
        j = {"raw": b[:1500].decode("utf-8", "replace")}
    print(json.dumps(j, indent=2)[:2000])
    out = {"pushed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "owner": OWNER, "slug": SLUG, "title": TITLE, "status": st, "response": j,
           "nb_bytes": NBPATH.stat().st_size}
    if j.get("versionNumber"):
        out["version"] = j["versionNumber"]
        out["ref"] = j.get("ref")
    (STATE / "publish.json").write_text(json.dumps(out, indent=2))
    if st != 200 or j.get("error"):
        print("PUSH FAILED"); sys.exit(2)


if __name__ == "__main__":
    main()
