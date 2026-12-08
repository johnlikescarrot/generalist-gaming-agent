#!/usr/bin/env python3
"""Account reconnaissance: kernels, submissions, limits. Backs off on 429."""
import json, os, re, subprocess, sys, time
from pathlib import Path

COMP = "generalist-gaming-agent"
ROOT = Path(__file__).resolve().parents[1]


def cli(args, timeout=300, retries=8):
    last = ""
    for attempt in range(1, retries + 1):
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        last = (p.stdout or "") + (p.stderr or "")
        if p.returncode == 0:
            return 0, last
        if "429" in last or "rate limited" in last.lower():
            time.sleep(min(20 * attempt, 120))
            continue
        return p.returncode, last
    return p.returncode, last


def main():
    out = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    c, o = cli(["kaggle", "kernels", "list", "--mine", "--page-size", "50"])
    out["kernels_rc"], out["kernels"] = c, o
    c, o = cli(["kaggle", "competitions", "submissions", "-c", COMP, "--csv"])
    out["subs_rc"], out["subs"] = c, o
    c, o = cli(["kaggle", "competitions", "list", "--search", COMP, "--csv"])
    out["comp_rc"], out["comp"] = c, o
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate()
        out["username"] = a.config_values.get("username")
        try:
            out["limits"] = str(a.competition_get_submission_limits(COMP))
        except Exception as e:
            out["limits_err"] = f"{type(e).__name__}: {e}"
        try:
            out["leaderboard"] = str(a.competition_leaderboard_view(COMP))[:4000]
        except Exception as e:
            out["lb_err"] = f"{type(e).__name__}: {e}"
    except Exception as e:
        out["api_err"] = f"{type(e).__name__}: {e}"
    for k in ("kernels", "subs"):
        print(f"--- {k}\n{out.get(k,'')}\n")
    print(json.dumps({x: out[x] for x in out if x not in ("kernels", "subs")}, indent=2)[:3000])
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / "recon.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    scores = [float(x) for x in re.findall(r"(?<![\d.])(0\.\d{3,6})(?![\d])", out.get("subs", ""))]
    print("parsed scores:", scores)


if __name__ == "__main__":
    main()
