"""Push our submission notebook to Kaggle as a kernel version and report the version number.

Sets id from $KAGGLE_OWNER (GitHub Actions discovers it) — the kernel slug is derived from the title.
"""
import json, os, pathlib, sys, time
sys.path.insert(0, "ci")
from kg import call, jcall
from kernel_meta import meta, write


def whoami():
    st, j = jcall("https://www.kaggle.com/api/v1/kernels/list?pageSize=3&group=profile")
    if st == 200 and isinstance(j, list) and j:
        return j[0]["ref"].split("/")[0]
    return None


def main():
    title = os.environ["KERNEL_TITLE"]
    owner = os.environ.get("KAGGLE_OWNER") or whoami()
    if not owner:
        print("FATAL: cannot determine kaggle owner (need KAGGLE_OWNER or an existing kernel)")
        sys.exit(1)
    slug = os.environ.get("KERNEL_SLUG") or "-".join(
        "".join(c if c.isalnum() else "-" for c in title.lower()).split("-")[:6]).strip("-")
    code = pathlib.Path(os.environ.get("CODE_FILE", "notebook/gga_submission.py"))
    if not code.exists():
        print("FATAL: missing", code); sys.exit(1)
    m = meta(title, code_file=str(code), dataset_sources=json.loads(os.environ.get("DATASET_SOURCES", "null")),
             kernel_sources=json.loads(os.environ.get("KERNEL_SOURCES", "null")))
    m["id"] = f"{owner}/{slug}"
    md = write("kernel_push/kernel-metadata.json", m)
    print(md.read_text())
    st, b = call("https://www.kaggle.com/api/i/kernels.KernelsApiService/SaveKernel", method="POST", data={
        "id": 0, "slug": slug, "newTitle": title, "text": code.read_text(),
        "language": "python", "kernelType": "notebook", "isPrivate": True,
        "enableGpu": True, "enableTpu": False, "enableInternet": False,
        "machineShape": "NvidiaRtxPro6000",
        "datasetDataSources": m["dataset_sources"],
        "kernelDataSources": m["kernel_sources"],
        "competitionDataSources": m["competition_sources"],
        "modelDataSources": m["model_sources"],
    })
    print("SaveKernel ->", st, b[:600])


if __name__ == "__main__":
    main()
