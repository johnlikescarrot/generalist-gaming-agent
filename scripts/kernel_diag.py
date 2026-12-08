#!/usr/bin/env python3
"""Pull a kernel's status + outputs/logs via Kaggle CLI and summarize errors.
Writes diag_summary.txt + raw text outputs under --out (committed back by CI)."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

def run(cmd, timeout=600):
    print("+", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    print((p.stdout or "")[-4000:]); print((p.stderr or "")[-2000:], file=sys.stderr)
    return p.returncode, (p.stdout or "") + (p.stderr or "")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", default="submissions/v1/diag")
    args = ap.parse_args()
    outdir = Path(args.out); outdir.mkdir(parents=True, exist_ok=True)
    lines = []
    rc, out = run(["kaggle", "kernels", "status", args.ref], timeout=180)
    lines.append(f"status rc={rc}\n{out[-2000:]}")
    rc, out = run(["kaggle", "kernels", "files", args.ref], timeout=180)
    lines.append(f"files rc={rc}\n{out[-3000:]}")
    dl = outdir / "raw"; dl.mkdir(exist_ok=True)
    rc, out = run(["kaggle", "kernels", "output", args.ref, "-p", str(dl)], timeout=900)
    lines.append(f"output rc={rc}\n{out[-2000:]}")
    files = sorted(p for p in dl.rglob("*") if p.is_file())
    lines.append("downloaded files:")
    for f in files:
        lines.append(f"  {f.relative_to(dl)}  {f.stat().st_size} bytes")
    pat = re.compile(r"traceback|error|exception|failed|killed|oom|timeout|no such file|modulenotfound|nameerror|syntaxerror", re.I)
    for f in files:
        if f.suffix.lower() in (".log", ".txt", ".ipynb", ".json", ".md") and f.stat().st_size < 20_000_000:
            try:
                text = f.read_text(errors="replace")
            except Exception as e:
                lines.append(f"--- {f.name}: unreadable ({e})"); continue
            lines.append(f"\n===== {f.relative_to(dl)} (tail) =====")
            lines.append("\n".join(text.splitlines()[-60:]))
            hits = [ln for ln in text.splitlines() if pat.search(ln)]
            if hits:
                lines.append(f"----- error-pattern lines in {f.name} (last 80) -----")
                lines.append("\n".join(hits[-80:]))
        elif f.stat().st_size > 5_000_000:
            f.unlink(); lines.append(f"  (removed oversized {f.name})")
    summary = "\n".join(lines)
    (outdir / "diag_summary.txt").write_text(summary)
    print(summary[-12000:])

if __name__ == "__main__":
    main()
