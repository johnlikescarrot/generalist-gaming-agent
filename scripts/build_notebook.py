#!/usr/bin/env python3
"""Build submissions/<slug>/notebook.ipynb from agent/*.py (single source of truth).

The notebook is self-contained: it inlines cognita_tier0.py and agent.py, finds the
competition dataset + any attached model, starts a server if one is present, and
serves the agent.
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SLUG = sys.argv[1] if len(sys.argv) > 1 else "a65-cognita"
OUT = ROOT / "submissions" / SLUG

SETUP = '''# ============================================================================
# A65 Cognita — Generalist Gaming Agent
# Tier 0 scripted controllers -> Tier 1 coach-written controllers ->
# Tier 2 stateless fast actor -> Tier 3 stateful per-game coach
# ============================================================================
import os, sys, time, subprocess, pathlib, json
NOTEBOOK_T0 = time.time()
os.environ.setdefault("PYTHONHASHSEED", "0")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
WORK = pathlib.Path("/kaggle/working"); WORK.mkdir(parents=True, exist_ok=True)
INPUT = pathlib.Path("/kaggle/input")
COMP = "generalist-gaming-agent"
print("notebook start", time.strftime("%H:%M:%S"))


def find(pattern, root=INPUT):
    hits = sorted(pathlib.Path(root).rglob(pattern))
    return hits[0] if hits else None


protocol = find("gga/protocol.py")
assert protocol is not None, "competition dataset is not attached"
HARNESS = protocol.parent.parent
KIT = find("kit/wheels")
KIT = KIT.parent if KIT else None
sys.path.insert(0, str(HARNESS))
print("harness:", HARNESS, "| kit:", KIT)

# offline browser + wheels from the competition kit (only needed for a local
# sample-game run; harmless in the rerun)
if KIT is not None:
    try:
        subprocess.run(f"cp -r {KIT}/browsers /tmp 2>/dev/null; chmod -R +x /tmp/browsers 2>/dev/null",
                       shell=True, timeout=180)
        subprocess.run(f"dpkg -i {KIT}/debs/*.deb > /dev/null 2>&1", shell=True, timeout=240)
        subprocess.run(f"pip install -q --no-index --find-links {KIT}/wheels playwright pillow numpy",
                       shell=True, timeout=300)
    except Exception as e:
        print("kit setup skipped:", repr(e)[:160])
print(f"setup done at {time.time()-NOTEBOOK_T0:.0f}s")
'''

MODEL = '''# ============================================================================
# Optional model server (SGLang) for tiers 2/3. Everything is best-effort: with no
# attached model the agent still plays all 32 games with tiers 0/1.
# ============================================================================
import glob, socket, threading, urllib.request

MODEL_PORT = int(os.environ.get("A65_MODEL_PORT", "8001"))
SERVED_NAME = os.environ.get("A65_MODEL_NAME", "flashnext")
A65_MODEL_READY = False


def _port_open(port, host="127.0.0.1"):
    s = socket.socket(); s.settimeout(0.4)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def _is_model_dir(d: pathlib.Path) -> bool:
    try:
        cfg = json.loads((d / "config.json").read_text())
    except Exception:
        return False
    mt = str(cfg.get("model_type", ""))
    tc = cfg.get("text_config") or {}
    big = (cfg.get("num_experts") or tc.get("num_experts")
           or cfg.get("num_hidden_layers") or tc.get("num_hidden_layers"))
    return mt.startswith(("qwen", "llama", "gemma", "mistral", "deepseek", "kimi")) and bool(big)


def _find_model():
    cands = []
    for idx in sorted(INPUT.rglob("model.safetensors.index.json")):
        cands.append(idx.parent)
    for cfgp in sorted(INPUT.rglob("config.json")):
        cands.append(cfgp.parent)
    seen = set()
    for d in cands:
        if d in seen:
            continue
        seen.add(d)
        if _is_model_dir(d) and any(d.glob("*.safetensors")):
            return d
    return None


def _find_drafter():
    best = None
    for p in sorted(INPUT.rglob("*.safetensors")):
        if "draft" in str(p).lower():
            best = p.parent
    return best


def start_model():
    global A65_MODEL_READY
    if _port_open(MODEL_PORT):
        A65_MODEL_READY = True
        print("a server already listens on", MODEL_PORT)
        return
    mdir = _find_model()
    if mdir is None:
        print("no attached model -> tiers 0/1 only")
        return
    ddir = _find_drafter()
    print("model:", mdir, "| drafter:", ddir)
    args = ["--model-path", str(mdir), "--port", str(MODEL_PORT),
            "--served-model-name", SERVED_NAME, "--mem-fraction-static", "0.88",
            "--context-length", os.environ.get("A65_CTX", "32768"),
            "--trust-remote-code", "--disable-radix-cache"]
    if ddir:
        args += ["--speculative-algorithm", "EAGLE",
                 "--speculative-draft-model-path", str(ddir),
                 "--speculative-num-steps", "3", "--speculative-eagle-topk", "1",
                 "--speculative-num-draft-tokens", "4"]
    cmd = [sys.executable, "-m", "sglang.launch_server"] + args
    print("$", " ".join(cmd)[:400])
    log = open(WORK / "serve.log", "w")
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    deadline = NOTEBOOK_T0 + 11.5 * 60
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{MODEL_PORT}/health", timeout=3) as r:
                if r.status == 200:
                    A65_MODEL_READY = True
                    print(f"model ready at {time.time()-NOTEBOOK_T0:.0f}s")
                    return
        except Exception:
            pass
        if proc.poll() is not None:
            print("server exited early; tail of serve.log:")
            try:
                print(log.name)
            except Exception:
                pass
            break
        time.sleep(5)
    print("model not ready in budget -> scripted tiers keep playing")


start_model()
'''

SELFTEST = '''# ============================================================================
# Self-test fallback server: a tiny OpenAI-compatible stub so the commit run
# exercises the actor/coach code paths. The rerun uses the real model.
# ============================================================================
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _stub_reply(system_text: str) -> str:
    if "SCREEN:" in system_text:
        return ("SCREEN: game view\\nSCORE: ?\\nLEARNED: exploring the level\\n"
                "PLAN: keep inputs going toward the objective\\nMODE: live\\n"
                "ACT: hold ArrowRight 500")
    return "hold ArrowRight 500"


if not A65_MODEL_READY:
    class _Stub(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = json.dumps({"status": "ok", "model": SERVED_NAME}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
            except Exception:
                req = {}
            system_text = ""
            for m in req.get("messages") or []:
                c = m.get("content")
                if m.get("role") == "system" and isinstance(c, str):
                    system_text = c
            out = json.dumps({"choices": [{"message": {"content": _stub_reply(system_text)}}],
                              "usage": {"prompt_tokens": 64, "completion_tokens": 16}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    _srv = ThreadingHTTPServer(("127.0.0.1", MODEL_PORT), _Stub)
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    A65_MODEL_READY = True
    os.environ["A65_MODEL_URL"] = f"http://127.0.0.1:{MODEL_PORT}"
    print("self-test stub server on", MODEL_PORT)
'''

SERVE = '''# ============================================================================
# Serve. Unconditional: Kaggle starts the server during the rerun.
# ============================================================================
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

print(f"serving at {time.time()-NOTEBOOK_T0:.0f}s")
server = GGAInferenceServer()
try:
    server.run()
except Exception as e:
    print("run() ended:", repr(e)[:300])
    try:
        import pandas as pd
        pd.DataFrame({"id": [0], "score": [0.0]}).to_parquet(WORK / "submission.parquet")
        print("placeholder submission.parquet written")
    except Exception as e2:
        print("parquet fallback failed:", repr(e2)[:200])
'''

MD = """# A65 Cognita — a four-tier generalist gaming agent

| tier | what | latency |
|---|---|---|
| 0 | scripted pixel controllers (genre-classified, model-free) | 0 ms |
| 1 | coach-written `control(s)` controllers, 75 s lease | 5 Hz |
| 2 | stateless greedy actor: one compact command line -> `sequence` | ~0.3 s |
| 3 | stateful per-game coach: SCREEN/SCORE/LEARNED/PLAN/MODE/ACT | ~2 s |

The agent degrades gracefully: with no model attached it still plays every game
(tiers 0/1 + deterministic probes), so a submission always yields a score.

Architecture derived from the public 0.429 / 0.415 / 0.388 entries; see
`analysis/README.md` in the source repository.
"""


def cell(src: str, kind: str = "code") -> dict:
    c = {"cell_type": kind, "metadata": {}, "source": src.splitlines(keepends=True)}
    if kind == "code":
        c.update({"execution_count": None, "outputs": []})
    return c


def main() -> int:
    tier0 = (ROOT / "agent" / "cognita_tier0.py").read_text()
    agent = (ROOT / "agent" / "agent.py").read_text()
    import base64
    t0_b64 = base64.b64encode(tier0.encode()).decode()
    ag_b64 = base64.b64encode(agent.encode()).decode()
    write = ('# ============================================================================\n'
             '# The agent (single source of truth: agent/*.py in the repository)\n'
             '# ============================================================================\n'
             'import base64 as _b64\n'
             'TIER0_SRC = _b64.b64decode(\n' +
             '    "' + t0_b64 + '").decode()\n\n'
             'AGENT_SRC = _b64.b64decode(\n' +
             '    "' + ag_b64 + '").decode()\n\n'
             '(WORK / "cognita_tier0.py").write_text(TIER0_SRC)\n'
             '(WORK / "agent.py").write_text(AGENT_SRC)\n'
             'sys.path.insert(0, str(WORK))\n'
             'print("agent.py:", (WORK / "agent.py").stat().st_size, "bytes")\n'
             'import agent as a65_agent\n'
             'a65_agent.MODEL_URL = os.environ.get("A65_MODEL_URL", f"http://127.0.0.1:{MODEL_PORT}")\n'
             'print("Agent:", a65_agent.Agent)\n')
    nb = {
        "cells": [cell(MD, "markdown"), cell(SETUP), cell(MODEL), cell(SELFTEST),
                  cell(write), cell(SERVE)],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4, "nbformat_minor": 5,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notebook.ipynb").write_text(json.dumps(nb, indent=1))
    print("wrote", OUT / "notebook.ipynb", (OUT / "notebook.ipynb").stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
