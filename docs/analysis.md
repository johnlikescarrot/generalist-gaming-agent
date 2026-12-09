# Generalist Gaming Agent — pipeline & entry analysis

Snapshot times are UTC. Everything here is produced by the Actions pipeline in
`scripts/`; artifacts land in `research/` (pulled entries, text-only) and
`submissions/` (push/submit log).

## Why a pipeline

This development sandbox can reach only github.com / pypi.org. Kaggle is
reachable **only** from GitHub Actions, so the loop is:

1. sandbox edits code, commits, pushes to the session branch;
2. `.github/workflows/gga.yml` runs on every push that touches `.gga/job.json`;
3. the job does the Kaggle work (pull entries, push a notebook version, submit);
4. the job commits its report back to the branch (`[skip ci]`), so the sandbox can
   read the result without touching kaggle.com.

Job kinds: `probe`, `collect` (batched, rate-limit aware), `build`, `submit`.

## Competition shape (from the Data/Overview tabs)

- 32 browser games, 10 genres, 10 game-minutes each; one agent instance plays all 32.
- 4 sample games are shipped (`asteroid_capitalist`, `blarglike`, `cavebots`, `off_line`);
  the other 28 are hidden and only reach the agent as pixels + a short brief.
- Score per game = clamp((value - floor) / (human - floor), 0, 1); the public LB is the
  mean over 16 games **including the 4 sample games**, the private LB is the mean over
  the other 16.
- Reply latency is the dominant constraint: a reply lands at the first 200 ms decision
  point after it arrives; anything slower than ~1.25 s costs most of a real-time game's
  score (measured by the 0.429 notebook's author: 0.825 -> 0.259 -> 0.118 for 0 / 0.4 /
  1.25 s of delay).
- Limits: 15 min startup (model server included), 90 s per decision, internet off,
  RTX Pro 6000 96 GB, 5 submissions/day, ~6 h until a score appears.

## Public code listing (score descending, pulled 2026-12-08)

| # | Entry | Public score | Pulled |
|---:|---|---:|---|
| 1 | ozertuu/gga-agent-0-429 | 0.429 | source + log |
| 2 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode | 0.415 | source + log |
| 3 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin | 0.410 | (batch) |
| 4 | dosjannazirbayev/notebook47bfca4f36 | 0.401 | (batch) |
| 5 | flexonafft/qwen-you-have-10-minutes-gga | 0.392 | (batch) |
| 6 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor | 0.388 | (batch) |
| 7 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 | 0.388 | (batch) |
| 8 | ozertuu/gga-sglang-cache-builder | 0.387 | (batch) |
| 9 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | 0.387 | (batch) |
| 10 | dennis6886/gga-agent-qwen-actor-and-background-coach | 0.386 | (batch) |
| 11 | evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local | 0.385 | (batch) |
| 12 | salemali7/gga-v7-hud-3min-video-check-the-output | 0.383 | (batch) |
| 13 | dariushafshar/gga-0-371-0-344-coach-actor-one-line-knob | 0.367 | (batch) |
| 14 | ctogaurav/gga-v39-fresh-stall | 0.366 | (batch) |
| 15 | asteriospanoras/gga-best-public-agents-explained-in-pictures | 0.361 | (batch) |
| 16 | alexchilton/gga-0-369-failure-two-frames-measured | 0.361 | (batch) |

Pinned starter notebooks (`martynaplomecka/gga-starter-*`, 0.058 / 0.093) are excluded.

## What the top entries actually are

They are **not** ten independent designs: 1-15 are a single ancestor stack with
different knobs, credits publicly chained.

Common architecture (verified in the pulled 0.429 and 0.415 sources):

| Part | Role |
|---|---|
| `Qwen3.8-Flash-Next` 125B MoE / 6B active, W4A16 AutoRound + MTP drafter | the only model; served by the Pennyroyal SGLang fork (v2.5.3) on localhost:8001, own CPython 3.12 venv, ~6-13 min startup budget |
| background "thinking coach" thread | stateful ~45k-token conversation, one request at a time, keeps a journal of lessons; replies older than ~12 s of game time dropped |
| fast "actor" | one-image replies every ~0.2-0.45 s, small prompt, 0-999 coordinate grid |
| closed-loop Python controller | coach writes a tiny `control(s)` program the notebook runs at 5 Hz against the pixels (`s.find`, `s.me`, `s.moving`, `s.lead`); used for real-time genres where a 2 s LLM reply cannot react |
| start step / menu probe | clicks through title screens and menu candidates using the controls named in the brief |
| scripted solvers | `asteroid_capitalist`, `blarglike`, `cavebots`, `off_line` solved by hand-written pixel solvers, chosen by `game_id` |
| input feedback attribution | credits screen changes to the *previous* program (off-by-one fix), 1.5 s program commit window, `skip` while a timed program plays |

Design implications the authors measured and published:

- Real-time score is a **latency** problem, not a model-quality problem (0.4 s vs 0 / 1.25 s).
- Faster model is not better (Gemma 4 26B-A4B: 0.036 vs 0.091 for the 31B).
- "Think mode" detectors and game-over-restart handlers failed their own bars.
- Re-aiming clicks on newer frames was null.
- Board noise is 0.001-0.01, so single-knob changes need repeats before being believed.

## Ceiling analysis (the > 0.588 target)

The public LB includes the 4 sample games, which the scripted solvers take to ~1.0
(capped). Solving 4 of 16 games at ~1.0 is worth `4/16 = 0.25` of the public mean, so the
other 12 games carry `0.588 - 0.25 = 0.338`, i.e. an average of ~0.45 on the hidden-game
subset. The private LB has **no** sample games, so the private mean of a 0.588-equivalent
stack is that hidden-game average, ~0.45.

Consequences for our plan:

- GGA public scores are a poor proxy for the prize: chasing the public number means
  optimising the 4 solvable games (already at the cap) instead of the 28 hidden ones.
- The 0.588 public score is the current #1 and is the one we are asked to beat, so our
  submissions must beat it *on the public board*, which means: keep the solvers, and lift
  the 12 non-sample public games from ~0.30 (0.429-stack level) to ~0.45+.
- Per-decision latency is the lever with the most measured headroom (the authors' own
  delay experiment shows up to +0.5 per real-time game between 1.25 s and ~0.2 s replies).

## Plan

1. Reproduce the strongest pulled stack in our own notebook and confirm it scores at the
   same level (sanity check of the push/submit pipeline).
2. Change one thing at a time in the direction the evidence points, keeping the 5/day
   submission budget in mind:
   - drop the coach's per-reply latency (the coach is the slow path; keep the controller path),
   - widen the controller's mandate (real-time genres), keep the actor only for planning,
   - tighten the start step (games lost in menus/title screens score 0 for 10 minutes),
   - per-genre routing by the brief instead of one global policy.
3. Organise the PRs and this document by measured score: every merged change carries the
   submission id and score that justified it.
