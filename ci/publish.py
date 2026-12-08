"""Push notebook/gga_submission.ipynb to Kaggle as a new kernel version (runs the kernel).

Env: KAGGLE_API_TOKEN, OWNER, KERNEL_SLUG, TITLE, NB
Writes ci_state/publish.json.
"""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall

OWNER = os.environ.get("OWNER", "sonnguyen10")
SLUG = os.environ.get("KERNEL_SLUG", "gga-arena-submission")
TITLE = os.environ.get("TITLE", "GGA Arena Submission")
NBPATH = pathlib.Path(os.environ.get("NB", "notebook/gga_submission.ipynb"))
STATE = pathlib.Path("ci_state"); STATE.mkdir(exist_ok=True)

DATASETS = json.loads(os.environ.get("DATASETS") or '["dfranzen/pennyroyal-v253"]')
KERNELS = json.loads(os.environ.get("KERNELS") or '["ozertuu/gga-sglang-cache-builder"]')
MODELS = json.loads(os.environ.get("MODELS") or json.dumps([
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1"]))
COMPETITIONS = json.loads(os.environ.get("COMPETITIONS") or '["generalist-gaming-agent"]')


def upsert():
    """Return (kernel_id, current_title) for our slug, or (None, None) if it does not exist yet.

    The list endpoint reports id 0, so the real numeric id comes from kernels/pull.
    """
    st, j = jcall(f"https://www.kaggle.com/api/v1/kernels/pull/{OWNER}/{SLUG}")
    if st == 200 and isinstance(j, dict):
        md = j.get("metadata") or {}
        kid = md.get("id") or md.get("idNullable")
        if kid:
            return int(kid), md.get("title")
    return None, None


def main():
    kid, cur_title = upsert()
    print("existing kernel:", kid, repr(cur_title))
    title = TITLE
    if kid is None:
        # a brand-new kernel: the title must be unique among our notebooks
        pass
    body = {
        "id": kid or 0,
        "slug": SLUG,
        "newTitle": title,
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
    j = None
    try:
        j = json.loads(b)
    except Exception:
        j = {"raw": b[:1500].decode("utf-8", "replace")}
    print("push ->", st, json.dumps(j)[:600])
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": st,
           "kernel_id": kid, "title": title, "nb_bytes": NBPATH.stat().st_size, "response": j}
    if isinstance(j, dict) and j.get("versionNumber"):
        rec["version"] = j["versionNumber"]
    elif isinstance(j, dict) and j.get("versionNumberNullable"):
        rec["version"] = j["versionNumberNullable"]
    (STATE / "publish.json").write_text(json.dumps(rec, indent=2))
    hist = STATE / "publish_history.jsonl"
    with hist.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if st != 200:
        print("PUSH FAILED")
        sys.exit(2)


if __name__ == "__main__":
    main()
