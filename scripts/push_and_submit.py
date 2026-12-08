#!/usr/bin/env python3
"""Push a Kaggle kernel (notebook) and optionally submit its version to the
Generalist Gaming Agent competition. Designed to run in GitHub Actions
(the Arena sandbox cannot reach kaggle.com).

Auth: env KAGGLE_API_TOKEN (KGAT_...) or KAGGLE_USERNAME/KAGGLE_KEY.
Username resolution: --username > env KAGGLE_USERNAME > API probes > `kernels list --mine`.
"""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
API = "https://www.kaggle.com/api/v1"
ROOT = Path(__file__).resolve().parents[1]
TOKEN = os.environ.get("KAGGLE_API_TOKEN", "").strip()


def repository_path(value, label):
    """Resolve an input path and refuse absolute paths or escapes via `..`/symlinks."""
    candidate = Path(value)
    if candidate.is_absolute():
        raise SystemExit(f"{label} must be a repository-relative path")
    resolved = (ROOT / candidate).resolve()
    if not resolved.is_relative_to(ROOT):
        raise SystemExit(f"{label} must stay inside the repository")
    return resolved


def run(cmd, timeout=600):
    print("+", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    print((p.stdout or "")[-6000:]); print((p.stderr or "")[-3000:], file=sys.stderr)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def probe_username():
    import urllib.request
    probes = [
        "/users/account", "/user/account", "/account", "/users/me",
        "/kernels/list?mine=true&page=1&page_size=1",
    ]
    for path in probes:
        try:
            req = urllib.request.Request(API + path, headers={"Accept": "application/json"})
            if TOKEN:
                req.add_header("Authorization", f"Bearer {TOKEN}")
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            text = json.dumps(data)
            m = re.search(r'"(?:userName|username|user_name)"\s*:\s*"([^"]+)"', text)
            if m:
                print(f"username from {path}: {m.group(1)}")
                return m.group(1)
            m = re.search(r'"ref"\s*:\s*"([^"/]+)/', text)
            if m and m.group(1) not in ("api.kaggle.com", "www.kaggle.com", "kaggle.com"):
                print(f"username from {path} ref: {m.group(1)}")
                return m.group(1)
        except Exception as e:
            print(f"probe {path} failed: {e}", file=sys.stderr)
    rc, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "5", "-v"], timeout=180)
    for line in out.splitlines():
        line = line.strip()
        m = re.match(r"^([\w.-]+)/[\w.-]+(?:,|$)", line)
        if m and m.group(1) not in ("api.kaggle.com", "www.kaggle.com", "kaggle.com"):
            return m.group(1)
    return None


def find_version(ref, slug):
    rc, out = run(["kaggle", "kernels", "list", "--mine", "--page-size", "30", "-v"], timeout=180)
    # CLI csv-ish output: try to locate version info via API list search
    import urllib.request
    for params in [f"search={slug}", "mine=true&page=1&page_size=30"]:
        try:
            req = urllib.request.Request(API + "/kernels/list?" + params, headers={"Accept": "application/json"})
            if TOKEN:
                req.add_header("Authorization", f"Bearer {TOKEN}")
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            items = data if isinstance(data, list) else data.get("kernels", [])
            for it in items:
                if (it.get("ref") or "").lower() == ref.lower():
                    for k in ("currentVersionNumber", "versionNumber", "version", "latestVersion"):
                        if it.get(k):
                            return int(it[k])
        except Exception as e:
            print(f"version probe {params} failed: {e}", file=sys.stderr)
    m = re.search(r"version\s*[:#]?\s*(\d+)", out, re.I)
    return int(m.group(1)) if m else 1


def wait_complete(ref, timeout_min):
    deadline = time.time() + timeout_min * 60
    while time.time() < deadline:
        rc, out = run(["kaggle", "kernels", "status", ref], timeout=120)
        low = out.lower()
        if "complete" in low and "incomplete" not in low:
            return True, out
        if any(w in low for w in ["error", "failed", "cancelled"]):
            return False, out
        print("... kernel not complete yet, waiting 60s")
        time.sleep(60)
    return False, "timeout waiting for kernel completion"


def submit(ref, version, message):
    forms = [
        ["kaggle", "competitions", "submit", COMPETITION, "-k", ref, "-v", str(version), "-f", "submission.parquet", "-m", message],
        ["kaggle", "competitions", "submit", "-c", COMPETITION, "-k", ref, "-v", str(version), "-f", "submission.parquet", "-m", message],
    ]
    run(["kaggle", "competitions", "submit", "--help"], timeout=60)
    last = ""
    for cmd in forms:
        rc, out = run(cmd, timeout=300)
        last = out
        if rc == 0 and "error" not in out.lower()[:2000]:
            return True, out
        print(f"submit form failed rc={rc}: {cmd[:4]}...", file=sys.stderr)
    return False, last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="dir containing the .ipynb (+ optional kernel-metadata.json template)")
    ap.add_argument("--title", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--username", default="")
    ap.add_argument("--message", default="GGA improved agent")
    ap.add_argument("--metadata-from", default="", help="kernel-metadata.json from a top-10 download to copy sources from")
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--no-submit", action="store_true")
    ap.add_argument("--wait-min", type=int, default=45)
    ap.add_argument("--force-run", action="store_true", help="skip reuse of existing kernel; push a new version WITH run (needed before submit if --no-run version rejected)")
    ap.add_argument("--allow-no-run-fallback", action="store_true", help="allow --no-run fallback when GPU sessions exhausted")
    args = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", args.slug):
        raise SystemExit("Kernel slug must contain only letters, digits, dots, underscores, or hyphens.")
    if args.wait_min < 1 or args.wait_min > 330:
        raise SystemExit("--wait-min must be between 1 and 330.")

    kdir = repository_path(args.dir, "--dir")
    submissions_root = (ROOT / "submissions").resolve()
    if not kdir.is_relative_to(submissions_root):
        raise SystemExit("--dir must point to a directory inside submissions/.")
    if not kdir.is_dir():
        raise SystemExit(f"Kernel directory does not exist: {kdir}")
    ipynbs = sorted(kdir.glob("*.ipynb"))
    if not ipynbs:
        raise SystemExit(f"No .ipynb in {kdir}")
    code_file = ipynbs[0].name

    username = args.username or os.environ.get("KAGGLE_USERNAME", "").strip() or probe_username()
    if not username:
        raise SystemExit("Could not determine Kaggle username. Pass --username or set KAGGLE_USERNAME.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", username):
        raise SystemExit("Kaggle username contains unsupported characters.")

    meta = {
        "id": f"{username}/{args.slug}", "title": args.title, "code_file": code_file,
        "language": "python", "kernel_type": "notebook", "is_private": False,
        "enable_gpu": True, "enable_internet": False,
        "machine_shape": "NvidiaRtxPro6000",
        "dataset_sources": [], "competition_sources": [COMPETITION],
        "kernel_sources": [], "model_sources": [],
    }
    tmpl = kdir / "kernel-metadata.json"
    if args.metadata_from:
        src = json.loads(Path(args.metadata_from).read_text())
        for k in ("dataset_sources", "model_sources", "kernel_sources", "docker_image", "machine_shape", "enable_tpu"):
            if src.get(k):
                meta[k] = src[k]
    elif tmpl.exists():
        old = json.loads(tmpl.read_text())
        for k in ("dataset_sources", "model_sources", "kernel_sources"):
            if old.get(k):
                meta[k] = old[k]
    else:
        # Defaults from the public 0.429 stack (ozertuu/gga-agent-0-429); overridden by --metadata-from when downloaded.
        meta["dataset_sources"] = ["dfranzen/pennyroyal-v253"]
        meta["model_sources"] = [
            "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
            "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
        ]
        meta["kernel_sources"] = ["ozertuu/gga-sglang-cache-builder"]
    (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print("kernel-metadata.json:\n", json.dumps(meta, indent=2))

    ref = meta["id"]
    result = {"ref": ref, "metadata": meta, "push_attempts": []}

    def status_text():
        rc, out = run(["kaggle", "kernels", "status", ref], timeout=120)
        return rc, out

    def status_state(out):
        low = out.lower()
        if "complete" in low and "incomplete" not in low:
            return "complete"
        if any(w in low for w in ("queued", "running", "pending", "started")):
            return "queued_or_running"
        if any(w in low for w in ("error", "failed", "cancelled")):
            return "error"
        return "unknown"

    def save():
        (kdir / "push_submit_result.json").write_text(json.dumps(result, indent=2))

    # Push (GPU-session retries) -> wait for completion. If the run ends in
    # ERROR with a transient infra signature (e.g. worker without visible
    # CUDA: "AssertionError: CUDA unavailable" in the proven backend cell),
    # pull the log and re-push a fresh version, up to 15 kernel attempts.
    # The identical backend cell passes on good workers (RTX PRO 6000 seen),
    # so re-rolling the worker assignment is the right fix. A completed run
    # with outputs is required before submitting.
    t_start = time.time()
    job_deadline = t_start + 335 * 60
    TRANSIENT_SIGS = ["cuda unavailable", "no cuda gpus", "libcuda.so",
                      "cuda driver", "failed to load cuda", "nvidia-smi",
                      "no supported device", "cuda initialization",
                      "no kernel image is available", "invalid device function"]
    kernel_attempt = 0
    ok, final_state, status_out, no_run_clean = False, "unknown", "", False
    while True:
        kernel_attempt += 1
        rc, out = status_text()
        state = status_state(out)
        result[f"pre_push_status_{kernel_attempt}"] = {"rc": rc, "state": state, "tail": out[-1000:]}
        pushed = state in ("complete", "queued_or_running") and not args.force_run
        if args.force_run and kernel_attempt == 1:
            print("force-run: skipping reuse of existing kernel", flush=True)
        elif pushed:
            print(f"kernel already exists (state={state}); reusing, skipping push", flush=True)
        no_run_clean = False
        push_deadline = min(t_start + args.wait_min * 60, job_deadline - 75 * 60)
        attempt = 0
        while not pushed and time.time() < push_deadline and attempt < 80:
            attempt += 1
            rc, out = run(["kaggle", "kernels", "push", "-p", str(kdir)], timeout=600)
            result["push_attempts"].append({"kernel_attempt": kernel_attempt, "attempt": attempt, "rc": rc, "elapsed_s": round(time.time() - t_start), "tail": out[-800:]})
            result["push_output_tail"] = out[-3000:]
            low = out.lower()
            if rc == 0 and "kernel push error" not in low and "maximum batch gpu" not in low and "409" not in low:
                pushed = True
                break
            rc2, out2 = status_text()
            st2 = status_state(out2)
            result[f"post_push_{kernel_attempt}_{attempt}_status"] = {"rc": rc2, "state": st2, "tail": out2[-1000:]}
            if st2 == "queued_or_running":
                print(f"kernel version queued/running after push attempt {attempt}; proceeding to wait", flush=True)
                pushed = True
                break
            wait_s = 300 if "maximum batch gpu" in low or "gpu session" in low else 120
            print(f"push attempt {attempt} failed (rc={rc}, state={st2}, elapsed={round(time.time()-t_start)}s); retry in {wait_s}s", flush=True)
            save()
            time.sleep(wait_s)
        if not pushed and args.allow_no_run_fallback:
            print("falling back to push --no-run (save version without GPU session)", flush=True)
            rc, out = run(["kaggle", "kernels", "push", "-p", str(kdir), "--no-run"], timeout=600)
            result["push_attempts"].append({"kernel_attempt": kernel_attempt, "attempt": "no-run", "rc": rc, "tail": out[-800:]})
            result["push_output_tail"] = out[-3000:]
            low = out.lower()
            if rc == 0 and "kernel push error" not in low and "maximum batch gpu" not in low and "409" not in low:
                pushed, no_run_clean = True, True
            else:
                rc2, out2 = status_text()
                if status_state(out2) in ("complete", "queued_or_running"):
                    pushed = True
        result["no_run_clean"] = no_run_clean
        save()
        if not pushed:
            print("PUSH NOT ACCEPTED within window (likely GPU sessions busy). Re-dispatch later.", flush=True)
            return
        if no_run_clean:
            ok, status_out, final_state = True, "skipped wait: version saved with --no-run", "complete"
        else:
            time.sleep(20)
            deadline = min(time.time() + 75 * 60, job_deadline - 5 * 60)
            ok, status_out, final_state = False, "", "unknown"
            while time.time() < deadline:
                rc, out = status_text()
                status_out = out
                final_state = status_state(out)
                if final_state == "complete":
                    ok = True
                    break
                if final_state == "error":
                    break
                print(f"... kernel state={final_state}, waiting 60s", flush=True)
                time.sleep(60)
        result["kernel_complete"] = ok
        result["final_state"] = final_state
        result["status_tail"] = status_out[-2000:]
        result["kernel_attempts"] = result.get("kernel_attempts", []) + [
            {"kernel_attempt": kernel_attempt, "ok": ok, "final_state": final_state, "elapsed_s": round(time.time() - t_start)}]
        save()
        if ok:
            break
        if final_state != "error":
            print(f"KERNEL NOT COMPLETE (state={final_state}). Re-dispatch this workflow to poll + submit without re-pushing.", flush=True)
            return
        sig = ""
        try:
            import shutil, tempfile
            kout = Path(tempfile.mkdtemp(prefix="kout_"))
            run(["kaggle", "kernels", "output", ref, "-p", str(kout)], timeout=600)
            log_text = ""
            for lf in sorted(kout.rglob("*")):
                if lf.is_file() and lf.suffix.lower() in (".log", ".txt") and lf.stat().st_size < 20_000_000:
                    log_text += lf.read_text(errors="replace")[-200000:]
            low_log = log_text.lower()
            for s_ in TRANSIENT_SIGS:
                if s_ in low_log:
                    sig = s_
                    break
            result[f"error_log_tail_{kernel_attempt}"] = log_text[-3000:]
            shutil.rmtree(kout, ignore_errors=True)
        except Exception as e:
            print(f"log pull failed: {e}", flush=True)
        result["last_error_signature"] = sig
        save()
        if sig and kernel_attempt < 15 and time.time() < job_deadline - 20 * 60:
            print(f"transient infra error ({sig!r}) on kernel attempt {kernel_attempt}; re-pushing new version", flush=True)
            args.force_run = True
            time.sleep(60)
            continue
        print(f"KERNEL ERROR (signature={sig!r}). Not retrying automatically; see diag workflow.", flush=True)
        return

    if args.submit and not args.no_submit:
        rc, out = run(["kaggle", "competitions", "submissions", COMPETITION], timeout=180)
        result["pre_submit_submissions"] = {"rc": rc, "tail": out[-2500:]}
        rc, out = status_text()
        result["pre_submit_status"] = {"rc": rc, "state": status_state(out), "tail": out[-1000:]}
        rc, out = run(["kaggle", "kernels", "files", ref], timeout=180)
        result["pre_submit_files"] = {"rc": rc, "tail": out[-2000:]}
        save()
        if no_run_clean:
            print("SKIP SUBMIT: --no-run version has no outputs (submission.parquet missing -> 400). Re-dispatch with force-run when GPU frees.", flush=True)
            return
        version = find_version(ref, args.slug)
        result["version"] = version
        sok, sout = submit(ref, version, args.message)
        result["submitted"] = sok
        result["submit_output_tail"] = sout[-3000:]
        print(f"SUBMITTED={sok} ref={ref} version={version}")
    (kdir / "push_submit_result.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2)[:6000])


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        import traceback
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)
        try:
            argv = sys.argv
            d = argv[argv.index("--dir") + 1] if "--dir" in argv else "submissions/v1"
            out = ROOT / d / "push_submit_result.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            prev = {}
            if out.exists():
                try:
                    prev = json.loads(out.read_text())
                except Exception:
                    prev = {}
            prev["error"] = tb[-4000:]
            out.write_text(json.dumps(prev, indent=2))
        except Exception:
            pass
        raise
