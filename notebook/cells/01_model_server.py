# %% [2] Policy model: offline vLLM server on the attached VLM, with a safe fallback
# The score is dominated by reply latency (a perfect player loses ~60% of its
# score at 0.4 s of delay), so this cell keeps the *load* short and the
# *decode* small: one image, <= 24 output tokens, greedy, no thinking.
# If no usable model is attached the notebook still plays: the agent's fast
# scripted policy runs alone.
import glob, json, os, re, shutil, signal, socket, subprocess, threading, time, urllib.request
from pathlib import Path

MODEL_PORT = 8001
MODEL_URL = f"http://127.0.0.1:{MODEL_PORT}"
SERVE_LOG = str(WORK / "serve.log")
MODEL_INFO = {"state": "starting", "name": None, "path": None}

def _is_model_dir(p: Path) -> bool:
    return (p / "config.json").is_file() and any(p.glob("*.safetensors")) or \
           (p / "config.json").is_file() and (p / "model.safetensors.index.json").is_file()

def find_models():
    """Every attached Hugging Face style model directory, smallest first."""
    hits = {}
    for cfg in IN.rglob("config.json"):
        d = cfg.parent
        try:
            j = json.loads(cfg.read_text())
        except Exception:
            continue
        if "architectures" not in j:
            continue
        size = sum(f.stat().st_size for f in d.glob("*.safetensors")) + \
               (10**12 if any(d.glob("*.gguf")) else 0)
        hits[str(d)] = {"dir": str(d), "size": size, "arch": j.get("architectures"),
                        "model_type": j.get("model_type"), "text_config": j.get("text_config", {}).get("model_type")}
    return sorted(hits.values(), key=lambda x: x["size"])

MODELS = find_models()
print(json.dumps(MODELS, indent=1)[:2000] or "no model attached")

def _health(timeout=1.5):
    try:
        with urllib.request.urlopen(f"{MODEL_URL}/health", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False

def launch(model_dir: str, max_len: int = 4096, gpu_frac: float = 0.90):
    args = [
        sys.executable, "-m", "vllm.entrypoints.openai.api_server",
        "--model", model_dir, "--served-model-name", "policy",
        "--port", str(MODEL_PORT), "--host", "127.0.0.1",
        "--max-model-len", str(max_len), "--gpu-memory-utilization", str(gpu_frac),
        "--limit-mm-per-prompt", "image=1", "--disable-log-requests",
        "--dtype", "bfloat16",
    ]
    log = open(SERVE_LOG, "a")
    print("$", " ".join(args))
    return subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)

PROC = None
if KNOBS["USE_MODEL"] and MODELS:
    # prefer a vision model that fits comfortably in 96 GB (<= 20 GB of weights)
    cand = [m for m in MODELS if m["size"] <= 20e9] or MODELS[:1]
    PROMPT_CAP = time.time() + 11.5 * 60      # leave 3.5 min of the 15 min budget
    for m in cand:
        if time.time() > PROMPT_CAP:
            break
        try:
            PROC = launch(m["dir"])
        except Exception as e:
            print("launch failed:", e)
            continue
        while time.time() < PROMPT_CAP:
            if _health():
                MODEL_INFO.update(state="ready", name=m.get("arch"), path=m["dir"])
                break
            if PROC.poll() is not None:
                print("server exited", PROC.returncode)
                break
            time.sleep(3)
        if MODEL_INFO["state"] == "ready":
            break
        with contextlib.suppress(Exception):
            os.killpg(PROC.pid, signal.SIGKILL)
        PROC = None
print("model:", MODEL_INFO)


def _data_url(jpeg_bytes: bytes) -> str:
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode()


def ask_model(system: str, jpeg_bytes: bytes, prompt: str, max_tokens: int = 24,
              timeout: float = 6.0, temperature: float = 0.0) -> str:
    """One cheap call: one image, short greedy answer, hard timeout."""
    if MODEL_INFO["state"] != "ready":
        return ""
    body = {
        "model": "policy",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": _data_url(jpeg_bytes)}},
                {"type": "text", "text": prompt},
            ]},
        ],
        "temperature": temperature, "top_p": 1.0, "max_tokens": int(max_tokens),
        "stop": ["\n"], "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(f"{MODEL_URL}/v1/chat/completions",
                                data=json.dumps(body).encode(),
                                headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        msg = d["choices"][0]["message"]
        return (msg.get("content") or "").strip()
    except Exception as e:
        print("model call failed:", repr(e)[:160])
        return ""
