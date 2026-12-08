#!/usr/bin/env python3
"""Push a notebook and submit it using the official kaggle CLI (needs `six`)."""
from __future__ import annotations
import json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as K  # noqa: E402

NB = ROOT / "notebook"


def run(cmd, timeout=1800):
    print("$", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, KAGGLE_API_TOKEN=K.TOKEN))
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-4000:], flush=True)
    return p.returncode, out


def set_meta(ref: str, title: str | None = None) -> dict:
    """Kaggle requires title to slugify to the kernel id's slug."""
    p = NB / "kernel-metadata.json"
    m = json.loads(p.read_text())
    m["id"] = ref
    slug = ref.split("/")[-1]
    m["title"] = title or slug.replace("-", " ").title()
    assert m["title"].lower().replace(" ", "-") == slug.lower(), (m["title"], slug)
    p.write_text(json.dumps(m, indent=1))
    return m


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    ref = sys.argv[2] if len(sys.argv) > 2 else "sonnguyen10/generalist-agent-solution"
    title = sys.argv[3] if len(sys.argv) > 3 else None
    res: dict = {"mode": mode, "ref": ref, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    if mode in ("push", "push-submit"):
        meta = set_meta(ref, title)
        res["meta"] = meta
        rc, out = run(["kaggle", "kernels", "push", "-p", str(NB)])
        res["push_rc"] = rc
        res["push_out"] = out[-3000:]
        res["push_ok"] = ("Kernel version" in out) or ("successfully" in out.lower())
    if mode in ("submit", "push-submit"):
        ver = os.environ.get("VERSION") or ""
        cmd = ["kaggle", "competitions", "submit", "-c", K.COMPETITION, "-k", ref,
               "-m", os.environ.get("MESSAGE") or "gga agent hpa"]
        if ver:
            cmd += ["-v", ver]
        else:
            cmd += ["-f"]          # CLI downloads/creates a fresh version
        rc, out = run(cmd)
        res["submit_rc"] = rc
        res["submit_out"] = out[-3000:]
    rc, out = run(["kaggle", "competitions", "submissions", "-c", K.COMPETITION])
    res["submissions_out"] = out[-4000:]
    (ROOT / "submissions").mkdir(exist_ok=True)
    (ROOT / "intel" / "cli_last.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("meta",)}, indent=1)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
