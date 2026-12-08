"""
Submit a notebook to Kaggle Generalist Gaming Agent competition (165501).
Uses KAGGLE_API_TOKEN (KGAT_...) via kaggle CLI.

Usage:
  KAGGLE_API_TOKEN=KGAT_... python scripts/submit_notebook.py --notebook notebooks/final/gga-high-performance.ipynb --message "msg"

Kaggle code-competition submission flow:
  1. Push notebook as kernel (kaggle kernels push) with competition code metadata
  2. Submit kernel version to competition (kaggle competitions submit ... -c generalist-gaming-agent --file ...? )
     For notebook-only competitions, the flow is:
       kaggle kernels push -p <dir>  (creates kernel)
       kaggle competitions submit -c generalist-gaming-agent -f <output> -m "<msg>" --kernel <ref>?
     Actually the CLI: `kaggle competitions submit -c <comp> -f <file> -m <msg>` where file is submission.parquet
     For code competitions, you submit via `kaggle kernels push` then `kaggle competitions submit` with kernel?
     The modern flow: push kernel with `competition` field, then the kernel's output submission.parquet is auto-submitted.
     We implement both: push kernel, then try competitions submit.

This script handles:
  - Creating kernel-metadata.json with competition_id
  - Pushing notebook
  - Submitting to competition
"""
import argparse, json, os, pathlib, subprocess, sys, shutil, time

def run(cmd, cwd=None):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    print(r.stdout[-6000:] if r.stdout else "")
    if r.stderr:
        print("STDERR:", r.stderr[-6000:])
    print("exit:", r.returncode)
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", required=True, help="Path to .ipynb")
    ap.add_argument("--message", default="GGA high-performance agent", help="Submission message")
    ap.add_argument("--title", default="GGA High-Performance Agent", help="Kernel title")
    ap.add_argument("--competition", default="generalist-gaming-agent")
    ap.add_argument("--competition-id", default="165501")
    args = ap.parse_args()

    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        print("ERROR: KAGGLE_API_TOKEN not set", file=sys.stderr)
        sys.exit(1)
    print(f"Token: {token[:8]}... len={len(token)}")

    nb_path = pathlib.Path(args.notebook)
    if not nb_path.exists():
        print(f"ERROR: notebook not found: {nb_path}", file=sys.stderr)
        sys.exit(1)

    # Prepare push dir
    push_dir = pathlib.Path("/tmp/kaggle-push")
    if push_dir.exists():
        shutil.rmtree(push_dir)
    push_dir.mkdir(parents=True)
    shutil.copy(nb_path, push_dir / nb_path.name)

    # kernel-metadata.json for code competition
    # id must be <username>/<slug>; we use a generic slug, Kaggle will assign on push if omitted?
    # Provide title, code_file, kernel_type, competition_sources
    meta = {
        "id": "gga-high-performance-agent",
        "title": args.title,
        "code_file": nb_path.name,
        "kernel_type": "notebook",
        "enable_gpu": True,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": [args.competition],
        "kernel_sources": [],
        "model_sources": [],
    }
    (push_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print("kernel-metadata.json:")
    print((push_dir / "kernel-metadata.json").read_text())

    # Push kernel
    print("\n=== Pushing kernel ===")
    r = run(["kaggle", "kernels", "push", "-p", str(push_dir)])
    if r.returncode != 0:
        print("Push failed. Trying with --title/--message flags...")
        r = run(["kaggle", "kernels", "push", "-p", str(push_dir), "--title", args.title, "--message", args.message])
    if r.returncode != 0:
        print("ERROR: kernel push failed", file=sys.stderr)
        sys.exit(1)

    # Parse kernel ref from output (e.g. "Kernel pushed to ...")
    # Try to list kernels to find our kernel
    print("\n=== Listing kernels ===")
    run(["kaggle", "kernels", "list", "--mine", "--page-size", "10"])

    # Submit to competition: for notebook competitions, `kaggle competitions submit` expects a submission file.
    # The notebook run produces submission.parquet in /kaggle/working. After push, we need to submit the kernel version.
    # Kaggle CLI supports: kaggle competitions submit -c <comp> -f <file> -m <msg>
    # For code comps, the recommended path is via the web UI "Submit to Competition" after Save & Run All.
    # CLI equivalent: `kaggle kernels push` already registers; then:
    #   kaggle competitions submit -c generalist-gaming-agent --kernel <kernel-ref> ??? (not all versions support)
    # We attempt the standard file-based submit if a submission.parquet exists locally, otherwise instruct.
    print("\n=== Competition submit ===")
    print("Note: For Kaggle code competitions, submission requires the notebook to be run (Save & Run All) then")
    print("'Submit to Competition' in the version viewer. The CLI push above creates the kernel;")
    print("the rerun + submit step must be triggered via the Kaggle web UI or API.")
    print("Attempting CLI submit (will succeed if submission.parquet present)...")
    # Look for submission.parquet
    candidates = list(pathlib.Path(".").rglob("submission.parquet")) + list(pathlib.Path("/tmp").rglob("submission.parquet"))
    if candidates:
        f = candidates[0]
        print(f"Found submission file: {f}")
        r = run(["kaggle", "competitions", "submit", "-c", args.competition, "-f", str(f), "-m", args.message])
        print("submit exit:", r.returncode)
    else:
        print("No local submission.parquet found (expected for code comp).")
        print("Kernel pushed successfully. Next step: open the kernel on Kaggle, Save & Run All, then Submit to Competition.")
        print(f"Kernel title: {args.title}")
        print(f"Message: {args.message}")

    print("\nDone.")

if __name__ == "__main__":
    main()
