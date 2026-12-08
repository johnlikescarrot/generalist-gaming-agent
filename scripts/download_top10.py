"""
Download top-10 scoring code entries from Kaggle Generalist Gaming Agent competition.
Uses KAGGLE_API_TOKEN (KGAT_...) via kaggle CLI / API.

Top 10 (sorted by scoreDescending, excludeNonAccessedDatasources=true):
 1. ozertuu/gga-agent-0-429 (0.429)
 2. kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode (0.415)
 3. shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin (0.410)
 4. dosjannazirbayev/notebook47bfca4f36 (0.401)
 5. flexonafft/qwen-you-have-10-minutes-gga (0.392)
 6. kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor (0.388)
 7. goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 (0.388)
 8. ozertuu/gga-sglang-cache-builder (0.387)
 9. areebbb/gga-0-387-when-should-an-agent-ignore-its-coach (0.387)
10. dennis6886/gga-agent-qwen-actor-and-background-coach (0.386)

Plus starters + next-best for context:
11. evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local (0.385)
12. martynaplomecka/gga-starter-gemma-4-31b-on-transformers (0.093)
13. martynaplomecka/gga-starter-drex-max-decision-model (0.058)
"""
import os, sys, json, subprocess, time, pathlib

TOP10 = [
    ("ozertuu", "gga-agent-0-429", 0.429),
    ("kindasomethin", "gga-0-415-thinking-coach-fast-actor-turn-mode", 0.415),
    ("shoryakumarmishra", "gga-rebuild-0-399-credited-kindasomethin", 0.410),
    ("dosjannazirbayev", "notebook47bfca4f36", 0.401),
    ("flexonafft", "qwen-you-have-10-minutes-gga", 0.392),
    ("kindasomethin", "gga-0-388-stateful-thinking-coach-fast-actor", 0.388),
    ("goodpjw2008", "gga-coach-agent-fixes-noise-a-b-lb-0-388", 0.388),
    ("ozertuu", "gga-sglang-cache-builder", 0.387),
    ("areebbb", "gga-0-387-when-should-an-agent-ignore-its-coach", 0.387),
    ("dennis6886", "gga-agent-qwen-actor-and-background-coach", 0.386),
]

EXTRA = [
    ("evgendvorkin", "gga-glitched-15-3-15-terraform-0-0-831-local", 0.385),
    ("martynaplomecka", "gga-starter-gemma-4-31b-on-transformers", 0.093),
    ("martynaplomecka", "gga-starter-drex-max-decision-model", 0.058),
]

OUT = pathlib.Path("notebooks/top10")
OUT.mkdir(parents=True, exist_ok=True)

def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    print(r.stdout[-4000:] if r.stdout else "")
    if r.stderr:
        print("STDERR:", r.stderr[-4000:])
    return r

def main():
    token = os.environ.get("KAGGLE_API_TOKEN", "")
    if not token:
        print("ERROR: KAGGLE_API_TOKEN not set", file=sys.stderr)
        sys.exit(1)
    print(f"Token prefix: {token[:8]}... len={len(token)}")

    # Ensure kaggle CLI
    run([sys.executable, "-m", "pip", "install", "-q", "kaggle", "six"])

    # Verify auth: list kernels for competition
    r = run(["kaggle", "kernels", "list", "--competition", "165501", "--sort-by", "score", "--page-size", "15"])
    print("kernels list exit:", r.returncode)

    manifest = []
    for i, (user, slug, score) in enumerate(TOP10 + EXTRA, 1):
        ref = f"{user}/{slug}"
        dest = OUT / f"{i:02d}_{score:.3f}_{user}_{slug}"
        dest.mkdir(parents=True, exist_ok=True)
        print(f"\n=== [{i}] {ref} score={score} -> {dest} ===")
        # kaggle kernels pull <ref> -p <dest> --metadata? Use -p
        for attempt in range(3):
            r = run(["kaggle", "kernels", "pull", ref, "-p", str(dest)])
            if r.returncode == 0:
                break
            print(f"retry {attempt+1}...")
            time.sleep(5)
        files = sorted(str(p) for p in dest.rglob("*") if p.is_file())
        print(f"downloaded {len(files)} files")
        for f in files:
            print(" ", f)
        manifest.append({"rank": i, "ref": ref, "score": score, "dest": str(dest), "files": files, "returncode": r.returncode})

    # Also pull competition data listing (not full 774MB unless needed)
    print("\n=== Competition data ===")
    run(["kaggle", "competitions", "list", "--search", "generalist"])
    run(["kaggle", "competitions", "files", "-c", "generalist-gaming-agent"])

    # Save manifest
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print("\nManifest written to notebooks/top10/manifest.json")
    # Summary table
    print("\n| Rank | Score | Kernel | Files |")
    print("|---|---|---|---|")
    for m in manifest:
        print(f"| {m['rank']} | {m['score']} | {m['ref']} | {len(m['files'])} |")

if __name__ == "__main__":
    main()
