# generalist-gaming-agent — Kaggle pipeline

Everything in this repo exists to do one thing: **download the top-scoring public
code entries of the Kaggle *Generalist Gaming Agent* competition, analyse them, build
a better agent notebook, and submit it** — with all the work driven by GitHub Actions
(the sandbox has no direct network route to kaggle.com; Actions runners do).

Competition: <https://www.kaggle.com/competitions/generalist-gaming-agent>
Top public notebook when this started: `ozertuu/gga-agent-0-429` (0.429),
leaderboard leader 0.588.

## The competition in one paragraph

One offline agent plays 32 real-time browser games (10-minute episodes, 200 ms
decision points, 90 s per decision). It only sees JPEG frames plus a short brief
(`description`, `controls`) and returns one of 11 tools (`click`, `move`, `drag`,
`scroll`, `press_key`, `hold_keys`, `key_down`, `key_up`, `wait`, `sequence`, `skip`).
Each game is scored 0..1 between "doing nothing" and a human baseline; the public
board averages 16 games (the 4 sample games are included), the private board the
other 16. Submissions are notebooks that must start an inference server.

## Pipeline

| stage | workflow | script | output |
| ----- | -------- | ------ | ------ |
| 1. discover | `01_discover_download.yml` (`task=download`) | `scripts/discover_top_entries.py` | `research/top_entries.json`, `research/ranking.md` |
| 2. download | same | `scripts/download_entries.py` | `research/entries/<owner>__<slug>/` (notebook source, session outputs, logs, input listing, `BUNDLE.md`) |
| 3. analyse | same | `scripts/analyze_entries.py` | `research/ANALYSIS.md`, `research/knobs.json`, `research/deltas.json` |
| 4. build | `scripts/build_candidate.py` | — | `kernels/<candidate>/` from a declarative `candidate.json` |
| 5. ship | same workflow (`task=publish`) | `scripts/push_submit.py` | Kaggle kernel version, competition submission, `research/submission_log.jsonl` |

`push_submit.py` has four actions: `push` (save + run on Kaggle, with exponential
backoff on Kaggle's 429s and the "Maximum batch GPU session count of 2 reached"
limit), `submit`, `ship` (`push` → wait for the run → `submit` its version) and
`status`/`submissions`.

### Triggering

```bash
WID=$(gh api repos/johnlikescarrot/generalist-gaming-agent/actions/workflows \
  --jq '.workflows[]|select(.path==".github/workflows/01_discover_download.yml").id')
# download / refresh the top 10
gh api -X POST repos/$REPO/actions/workflows/$WID/dispatches \
  -f ref=$BRANCH -f 'inputs[task]=download'
# retry the entries that hit rate limits
gh api -X POST ... -f 'inputs[task]=missing'
# push + run + submit a candidate
gh api -X POST ... -f 'inputs[task]=publish' \
  -f 'inputs[candidate]=c02_turn_tuned' -f 'inputs[action]=ship'
```

Workflows read `secrets.KAGGLE_API_TOKEN` (a `KGAT_…` access token) and commit
their small text outputs back to the branch. GitHub does not let the API fetch
Actions logs in this environment (`results-receiver…`: `EOF`), so every workflow
*commits* what it learned instead.

## What the top 10 entries are

See `research/ranking.md` and `research/ANALYSIS.md`. Summary:

* The public field is one family. `kindasomethin`'s **Stateful Thinking Coach +
  Fast Actor + Turn Mode** stack is the trunk; `ozertuu` serves it from a prebuilt
  SGLang cache (`gga-sglang-cache-builder`); `shoryakumarmishra` re-hosts it;
  `goodpjw2008`, `areebbb`, `dennis6886` and `flexonafft` add small guards.
* `dosjannazirbayev` (`notebook47bfca4f36`, title "v34 PRIVATE") is the most
  divergent branch: newer controller skills (`s.dodge`, `s.steer`, `s.rot_steer`,
  `s.grid`, `s.bfs`), native drag fix, strict score parser, cycle detection.
* Everyone uses the same model stack: Qwen3.8-Flash-Next W4A16 AutoRound + MTP
  drafter on `dfranzen/pennyroyal-v253` wheels, RTX Pro 6000, internet off,
  scripted pixel solvers for the 4 sample games (public-board only — worth nothing
  on the private board).

### Architecture that actually scores

1. **Fast actor** (~0.25 s per reply): one screenshot → one line of commands.
2. **Stateful thinking coach** (2000 reasoning tokens, prefix-cached 64k
   conversation kept per game): writes `SCREEN/SCORE/LEARNED/PLAN/MODE/ACT/CODE`.
3. **Closed-loop Python controllers**: in fast real-time games the coach writes
   `def control(s)` which runs every 0.2 s between coach replies (sandboxed, AST
   checked, 3-frame dry run before adoption).
4. **Turn mode**: for board/grid games the coach takes mouse-driven turns with a
   settle window (`TURN_SETTLE_S`) instead of racing the clock.
5. **Sample-game solvers**: scripted pixel solvers (`off_line`, `blarglike`,
   `asteroid_capitalist`, `cavebots`) — they lift the *public* board by a lot
   because the 4 sample games are in it.

## Candidates

| candidate | base | change | status |
| --------- | ---- | ------ | ------ |
| `c01_baseline_0429` | `ozertuu/gga-agent-0-429` | verbatim reproduction (pipeline baseline) | shipped first |
| `c02_turn_tuned` | `ozertuu/gga-agent-0-429` | `TURN_SETTLE_S` 0.8→0.7, `TURN_SETTLE_MAX_S` 3.0→2.5, `CTL_RESEND_S` 1.0→0.8 (more turns per game, holds stay alive) | queued |

`candidate.json` is the whole spec — a base entry plus knob replacements (and
optional literal cell patches), validated against the notebook by
`build_candidate.py`.

## Repo layout

```
.github/workflows/01_discover_download.yml   the only workflow (discover/download/analyse/publish)
scripts/kaggle_common.py                     auth + REST helpers
scripts/discover_top_entries.py              stage 1
scripts/download_entries.py                  stage 2
scripts/analyze_entries.py                   stage 3
scripts/build_candidate.py                   stage 4
scripts/push_submit.py                       stage 5
scripts/session_probe.py                     quota / submission diagnostics
research/                                    ranking, analysis, knobs, deltas, entries, logs
kernels/<candidate>/                         candidate.json + built notebook + metadata
```

## Notes and gotchas

* Kaggle throttles hard: `kernels/list`, `kernels/pull` and `kernels/output` return
  429 under concurrent use. `download_entries.py` records per-entry failures in
  `MANIFEST.json` and `--missing` retries only those.
* A Kaggle account may run **2 GPU sessions at once**; further pushes fail with
  `Maximum batch GPU session count of 2 reached`. `push` retries with backoff.
* Each submitted notebook takes ~6 hours to appear on the leaderboard, and repeat
  runs of a sampling agent move by 0.001–0.01.
* Notebooks run **without internet**; every dependency must be an attached
  dataset/model/kernel. Startup (installs, model server, `Agent.__init__`) has a
  15-minute budget, each decision 90 s, 9 h total.
