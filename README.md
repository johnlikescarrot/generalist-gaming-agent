# Generalist Gaming Agent

Work toward a >0.588 public score on Kaggle competition
[Generalist Gaming Agent (165501)](https://www.kaggle.com/competitions/generalist-gaming-agent).

Current public leaderboard #1 is 0.588 (private notebook); best *public* notebook
is 0.429 (`ozertuu/gga-agent-0-429`). Top public entries share one lineage:
Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter, dfranzen `pennyroyal-v253`
cache dataset) served via SGLang, with a stateful background "thinking coach",
a fast 1-image actor, program-commit windows, game-area crop, turn-mode
guards, and a Python closed-loop controller (`ctl`) that acts every 0.2 s
between model replies. See `docs/initial-research.md` and
`research/notebooks.json` for the recorded top-10 snapshot (2026-12-08).

## Pipeline (GitHub Actions — the Arena sandbox cannot reach kaggle.com)

1. **Download top-10** — `.github/workflows/download-top10.yml`
   (`scripts/download_top10.py`): lists kernels sorted by score descending,
   pulls each notebook + metadata, best-effort outputs/logs and declared
   dataset/competition sources, plus the competition archive. Model references
   are recorded in metadata but large model payloads are not mirrored. Kaggle
   permissions and Actions artifact limits can prevent individual files from
   being retained. Results are uploaded as the `top10-bundle` artifact;
   `top10/INDEX.md` summarizes scores, sources and key constants per entry. The older
   `.github/workflows/collect.yml` + `scripts/collect.py` collects the recorded
   snapshot in `research/notebooks.json`.
2. **Analyze** — compare constants/prompts/controllers across the top 10
   (see `ANALYSIS.md`), then synthesize verified ideas into a notebook under
   `submissions/vN/`. No notebook is considered validated just because its
   source or metadata was downloaded.
3. **Push + submit** — `.github/workflows/push-submit.yml`
   (`scripts/push_and_submit.py`) can push and, when explicitly enabled, submit
   a notebook version. Kaggle reruns may take hours to score; respect the
   competition's submission limit (five per day) and retain a score ledger.

### Authentication and handling

Set a repository Actions secret named `KAGGLE_API_TOKEN` (Settings → Secrets
and variables → Actions). Do not put API tokens in workflow-dispatch inputs,
source files, logs, or commits. The token previously pasted into chat should be
revoked and replaced before running Actions. The workflow deliberately has no
scheduled or repeated submission mode: runs require explicit dispatch and
submission must be intentionally enabled, so competition limits are not
bypassed.

## Score log

| Notebook | Public score | Notes |
|---|---:|---|
| (public top-1 baseline) ozertuu/gga-agent-0-429 | 0.429 | reference |
| Candidate notebook | — | Not yet built, evaluated, or submitted |

See `ANALYSIS.md` for the top-10 comparison and `SUBMISSIONS.md` for the
submission ledger (organized by score). Downloaded notebooks and data belong
in expiring Actions artifacts, not Git. Review downloaded code, respect source
licenses and competition rules, and treat public scores as noisy estimates.
A score above 0.588 cannot be promised without running and evaluating the
resulting notebook on Kaggle.
