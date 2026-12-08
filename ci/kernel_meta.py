"""Build kernel-metadata.json for our GGA submission notebook."""
import json, os, pathlib, sys

DATASET_PENNYROYAL = "dfranzen/pennyroyal-v253"
KERNEL_CACHE = "ozertuu/gga-sglang-cache-builder"
MODELS = [
    "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
]

def meta(title, code_file="notebook/gga_submission.py", slug=None, is_private=True,
         kernel_sources=None, dataset_sources=None, docker=None):
    return {
        "id": os.environ.get("KAGGLE_USERNAME_SLUG", "") or None,
        "title": title,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": is_private,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "machine_shape": "NvidiaRtxPro6000",
        "keywords": ["gga", "agent"],
        "dataset_sources": dataset_sources if dataset_sources is not None else [DATASET_PENNYROYAL],
        "kernel_sources": kernel_sources if kernel_sources is not None else [KERNEL_CACHE],
        "competition_sources": ["generalist-gaming-agent"],
        "model_sources": MODELS,
    }

def write(path, m):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({k: v for k, v in m.items() if v is not None}, indent=2))
    return p
