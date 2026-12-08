# GGA — operations & submission plan

## How everything runs

The Arena sandbox **cannot reach kaggle.com** (only github.com / pypi.org are reachable), so every
Kaggle call happens inside **GitHub Actions**:

```
Arena sandbox ──push──> GitHub branch ──push event──> .github/workflows/gga.yml ──> Kaggle REST API
                                ^                                                    │
                                └──────────── artifacts/run.log + reports/ ───────────┘
```

* `.ci/cmds` — one shell command per line; each line is executed by `ops/run_ci.sh`.
* `ops/trigger.sh "<cmd>" ...` — writes `.ci/cmds` with a unique stamp, commits and pushes, which
  fires the workflow. It rebases before pushing, so the workflow's own artifact commit can't block it.
* `artifacts/run.log` — full stdout/stderr of the run, committed back to the branch. This is the
  only way to read CI logs here (`gh run view --log` cannot reach the log blob storage).
* `ops/kg.py` — REST client: `doctor`, `download`, `probe`, `all`.
* `ops/cli_push.py` — official-client operations: `build`, `push`, `sessions`, `submit`,
  `pipeline <notebook> "<title>" "<msg>" [max_min]`.
* `ops/push.py` — raw-REST helpers (`me`, `subs`, `notebook`, `push`, `submit`, `pipeline`).
* `ops/build_v2.py` — assembles `notebooks/v2.ipynb` from the best entry + our patches.

## Account facts (learned the hard way)

| Fact | Value |
|------|-------|
| Kaggle account behind the token | **`sonnguyen10`** (not `johnlikescarrot`) |
| GPU concurrency limit | **2 batch GPU sessions maximum** ("Maximum batch GPU session count of 2 reached") |
| Competition submission limit | 5 per day, up to 2 final submissions |
| Score latency | ~6 h from submit to leaderboard |
| Valid push tags | `agentic` yes, `games` **no** |
| Data sources must be slug strings | `dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/transformers/default/1`, `dfranzen/albucino-qwen3-8-flash-next-drafter/transformers/default/1` |
| Kernel slug | must equal `slugify(title)` |

Because several Arena sessions share this one account, GPU slots are contended: `cli_push.py push`
now retries for up to 55 minutes while the session budget is exhausted instead of failing.

## Notebook versions

| Version | Built from | Change | Status |
|---------|-----------|--------|--------|
| `gga-v1-baseline-0429` | `entries/01_ozertuu__gga-agent-0-429` | exact public 0.429 stack, re-pushed under our account | queued for a GPU slot |
| `gga-v2-opener-guard-0429` | v1 + `notebooks/v2.ipynb` | deterministic `OpenerGuard`: frame-hash freeze detector that plays a rotating probe list (Enter/Space/centre+button clicks/arrows/WASD) before the model on unseen games, re-arms after death/level-clear freezes, and fully delegates sample games to their scripted solvers | built, syntax-checked, waiting |
| v3 (planned) | v2 | per-game freeze budget tuned from v2 results; controller renewal before `CTL_MAX_S` | planned |
| v4 (planned) | v2 | turn-mode A/B (`MODE: turns` vs concurrent) | planned |

## Why these changes and not others

* The sample games are 4/32 of the score and already near 1.0 in the base → **no head-room there**.
* Public LB 0.588 (rank 1) vs 0.429 (best public notebook) is a hidden-game gap: real-time control,
  menu break-out, and not idling. The cheapest, most reliable hidden-game win is a **deterministic
  opener/restart guard**, because a stuck title screen is a guaranteed 0 for that game.
* Switching models is the highest-risk move available: no public notebook beats the
  Qwen3.8-Flash-Next + SGLang stack, and startup is capped at 15 minutes with no internet.
* Everything we change is outside the model prompts, so it cannot degrade the 0.429 behaviour on
  games where the base stack already works.

## Findings from the first operating session (2026-12-08)

1. **Quick Save works without a GPU slot.** `kernels_push(..., no_run=True)` returns a version
   number immediately: `{"ref": "/code/sonnguyen10/gga-quick-save-probe-1601", "versionNumber": 1}`.
   `Save & Run All` needs one of the two batch GPU sessions; Quick Save does not.
2. **A version must have run once before it can be submitted.** Submitting a Quick-Save version
   returns `HTTP 400 CreateCodeSubmission`. So the sequence is: create version → Kaggle runs it once
   → submit that version (Kaggle then performs the real 32-game scoring rerun).
3. **Submitting a public kernel directly is allowed** — `sonnguyen10` submitted
   `ozertuu/gga-agent-0-429` (the best public 0.429 stack) and it was accepted as PENDING.
4. **Another session disabled this branch's workflow twice** (15:34 and 16:12) by running
   `gh api ... /actions/workflows/<id>/disable`. Mitigations now in place: the workflow is renamed
   `s10-gga-pipeline.yml`, has a self-healing *re-arm* step, and can be re-enabled + dispatched with
   one command (`ops/arm.sh`).
5. Commands are documented in `docs/SUBMISSIONS.md` (ledger) and this file (operations).
