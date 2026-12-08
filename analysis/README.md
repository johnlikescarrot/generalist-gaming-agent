# GGA Top-10 Code Entries — Comparative Analysis

Competition: **Generalist Gaming Agent** (165501) · research code competition
Metric: per-game progress mapped to `[0,1]` between *do-nothing* (0) and *human baseline* (1), capped at 1;
public LB = mean over 16 of 32 games (4 sample games included), private = other 16.

Public LB at time of writing: **#1 = 0.588** (Daniel Franzen), #2 = 0.505, #3 = 0.494 …
Our target: **> 0.588**.

Sources analysed (downloaded via `scripts/research.py pull`):

| Public LB | Kernel | Notes |
|---|---|---|
| 0.588 (public #1) | `dfranzen/*` (not public) | author of the ARC-AGI-3 milestone-2 solution; his datasets/wheels are the de-facto standard |
| 0.429+ | `ozertuu/gga-agent-0-429` | most-voted working agent (181 votes) |
| 0.429 | `zhitaozou/*` (3 clones) | clones of the above |
| 0.415 | `kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode` | the reference "coach + actor" architecture, best documented |
| 0.401 | `dosjannazirbayev/notebook47bfca4f36` | |
| 0.392 | `flexonafft/qwen-you-have-10-minutes-gga` | |
| 0.388 | `kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor` | stateless → stateful upgrade of the same design |
| 0.387 | `areebbb/gga-0-387-when-should-an-agent-ignore-its-coach` | ablation: when to trust the coach |
| 0.386 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | independent re-derivation of the same idea |
| 0.385 | `evgendvorkin/gga-glitched-15-3-15-terraform-0-0-831-local` | heavy game-specific controllers |

Everything converges on the same architecture; the score spread (0.35 → 0.59) is almost entirely
**model quality + serving latency + prompt design**, not algorithmic novelty.

---

## 1. The winning architecture (consensus of all entries)

```
                     ┌───────────────────────────────────────────┐
  obs.image ─────────┤  PERCEPTION                               │
  obs.info  ─────────┤  · crop game area from letterboxed page   │
  obs.frames ────────┤  · draw faint 0-999 axis grid (grounding) │
                     └───────────────┬───────────────────────────┘
                                     │
        ┌────────────────────────────┴─────────────────────────────┐
        │                                                          │
   ┌────▼─────────────┐                                   ┌────────▼───────────────┐
   │  ACTOR  (~0.3 s) │  every observation (200 ms grid)   │  COACH / PLANNER (~2 s)│
   │  small, greedy   │◄── PLAN / NOTES ───────────────────│  larger reasoning      │
   │  ONE line of a   │                                    │  SCREEN/SCORE/LEARNED/ │
   │  compact command │───  input + effect log ────────────►│  PLAN/MODE/ACT         │
   │  language        │                                    │  + CODE: controller    │
   └────┬─────────────┘                                   └────────────────────────┘
        │ compile to `sequence` (timed program, runs while the model thinks)
   ┌────▼──────────────────────────────────────────────────────────────────────────┐
   │  CONTROLLER (optional, 0.2 s): coach-written `control(s)` playing from pixels  │
   └───────────────────────────────────────────────────────────────────────────────┘
```

### 1.1 The four latency problems, and how each is solved

| Problem | Consequence | Solution used by the best entries |
|---|---|---|
| A VLM reply takes 0.3–2 s | 60–90 % of game time lost if one key per reply | **`sequence` programs**: one reply = a 0.3–1.5 s timed program of taps/holds/clicks |
| Shooters need 50 ms reactions | no LLM can dodge bullets | **coach writes a Python `control(s)` controller** that runs every 200 ms between replies (AutoPILOT idea) |
| Prompt grows unbounded | latency drift, OOM | **actor is stateless** (constant prompt), **coach is stateful** (one conversation per game, trimmed at ~44 k tokens) |
| Reply lands late | actions desynchronised | game-time bookkeeping: `lat_est` EWMA, `commit_until`, reply staleness drop (`COACH_STALE_S`) |

### 1.2 Command language (competition between tokens and expressiveness)

Replies are **one line**, ~15–25 tokens:

```
hold ArrowRight 500; hold ArrowRight+ArrowUp 300; hold ArrowRight
clicks 480 520 15; click 850 200
hold w+Mouse 610 340 600; hold d+Mouse 650 330
tap Space 3
wait 100
```

Compiled into `Action(tool="sequence", params={"steps": [...]})`; a trailing open-ended `hold`
persists until the next reply, so the character never stops moving while the model thinks.
`tap KEY N` for grid/turn-based games (holding moves only once there).

### 1.3 Coach protocol (the world model)

Stateful, one conversation per game. Reply format enforced:

```
SCREEN: what is on screen now
SCORE: the score/money/level shown, or ?
LEARNED: rules + facts established (carried forward), and what the last inputs did
PLAN: best concrete tactic for the next 30 s
MODE: live or turns
ACT: one line of commands to run now
```

* `MODE live` → a "fast player" replays PLAN several times a second until the next reply.
* `MODE turns` → only ACT runs, once, exactly as written; the coach is re-asked as soon as the screen settles.
* `LEARNED` is the persistent world model — this is what turns 0.388 → 0.415.
* Optional `CODE: <python control(s)>` for real-time games.

### 1.4 Safety rails (worth ~0.03–0.05 LB)

1. **`noop` memory**: screen hash → set of commands that changed nothing; never repeat them.
2. **Loop detection** → deterministic **`UNSTICK` cycle** (a fixed list of probe programs) when frozen ≥3 steps.
3. **Refusal tracking**: 3 refusals of `sequence` → permanently degrade to single-tool actions.
4. **Change attribution**: a reply takes effect at the *next* observation, so the screen delta seen now
   belongs to the *previous* program — the log must attribute effects to `run_entry`, not to what was just sent.
5. **Menu/game-over recovery**: click Play/Start/Retry/Continue/Next or press Enter/Space.
6. **Score tracking**: best value reached in the 10 minutes counts; after game over restart at once.

---

## 2. What the 0.588 gap consists of

The public #1 (`dfranzen`) is the author of the **ARC-AGI-3 milestone-2** solution. His stack is what the
0.429 entries *already reuse*:

| Component | Detail |
|---|---|
| Model | **Qwen3.8-Flash-Next** — 125 B MoE, ~6 B active, **AutoRound INT4 (w4a16)** |
| Draft head | `albucino-qwen3-8-flash-next-drafter` (MTP drafter) → speculative decoding, 2–3× decode |
| Server | **SGLang "Pennyroyal v2.5.3"** fork (wheelhouse for cp312), `--kv-cache-dtype fp8_e4m3`, `--mamba-scheduler-strategy extra_buffer`, `--enable-mixed-mamba`, flashinfer linear backend, CUDA-graph `max-bs=2`, `FR-Spec` token map |
| Inputs | `dfranzen/pennyroyal-v253` (wheels) + 2 `dfranzen` model datasets, attached to the notebook |
| Startup | server must answer within **13.5 min** of notebook start (hard limit 15 min) |

So the **gap is dominated by**:
1. **Model strength** (125 B MoE vs. 8 B dense / 31 B Gemma).
2. **Decode speed** (speculative decoding + fp8 KV + tuned CUDA graphs ⇒ more coach calls per game).
3. **Team-authored game-specific scripted solvers** for the 4 *sample* games — which are also **in the
   public 16**, so they contribute ~0.25 of the public score for free if solved near 1.0.

We cannot out-train him, but we **can** beat 0.588 by:
* reusing the same serving stack (public datasets, MIT-licensed per the competition rules),
* improving the **harness** rather than the model: better action-space utilisation, better
  unstick/recovery, better `MODE` detection, wider controller use, and *much* better prompt economics,
* and adding **deterministic controllers for game families** that don't need the LLM at all
  (paddle/catcher, lane runners, clickers, 2048-style slides) — these run at 5 Hz for the whole 10 min.

---

## 3. Our design: "A65 Cognita" — four-tier agent

```
Tier 0  SCRIPTED  : deterministic heuristic controllers by screen-stat fingerprint (no model)
Tier 1  CONTROLLER: coach-written control(s), 200 ms loop, 75 s lease, renewed by the coach
Tier 2  ACTOR     : stateless, greedy, ~0.25 s, compact command line -> sequence
Tier 3  COACH     : stateful per-game conversation, SCREEN/SCORE/LEARNED/PLAN/MODE/ACT
```

Improvements over the best public entry (each is cheap and measurable):

| # | Change | Why it should score more |
|---|---|---|
| 1 | **Tier-0 scripted detectors** run *before* the model: colour-histogram + object-count fingerprint classifies ~8 game families, installs a tuned controller immediately (0 ms latency, no model call) | the model burns 20–60 s per game discovering "this is a paddle game"; we start playing at t=0 |
| 2 | **Adaptive plan cadence** `PLAN_EVERY_S` modulates by observed screen-motion entropy (fast: 8 s, static puzzle: 25 s) | more coach calls in the games that need them, fewer where they waste time |
| 3 | **Dual-action replies**: every actor reply also carries a 1-step lookahead ("if the screen does X, do Y") compiled into a conditional sequence | cuts reaction latency for hazards in half |
| 4 | **Controller library**: coach may `CODE: use <name>` from a curated library (aim-shooter, paddle-follow, lane-dodge, click-through, corner-2048, platformer-right) instead of writing code | removes the #1 controller failure: bad colour constants |
| 5 | **Score-delta reward shaping in the prompt**: the coach's LEARNED is augmented with an automatic "score axis" detection (OCR-free: monotone-increase integer tracking from the HUD) | better PLAN quality, no hallucinated scores |
| 6 | **Turn/live auto-detection** by measuring frame change with zero input for 1 s at game start (the template guesses) | avoids losing entire puzzle games to `live` mode |
| 7 | **Greedy + fixed wall-clock padding** kept, but `ACT_SECONDS` adapts to measured `lat_est` | determinism (rules say variance 0.001–0.01) while not wasting time |
| 8 | **Sample-game specialists**: 4 sample games are public and in the public LB → deterministic solvers (they are shipped in `assets/`, so we can test them locally) | direct, guaranteed ~0.02–0.06 LB |

---

## 4. Harness facts we must respect (from the Data tab)

* `obs.image`: JPEG of the current frame; **pixels are the action coordinates** (0-999 grid in the
  reference agents, mapped to viewport).
* `obs.frames`: frames since the previous decision point; `obs.history`: up to 8 earlier full-size frames.
* `obs.info`: `description`, `controls`, `remaining_s`, `width`, `height`.
* `obs.last_action`: how the previous reply went, including refusals (`dropped` codes `reload`/`relaunch`).
* 20 fps, decision point every **4 frames = 200 ms**. A reply takes effect at the **first decision point
  after it arrives**. `skip` keeps the running inputs alive.
* One `Agent` instance plays all 32 games back to back; a new game starts when `obs.elapsed_s` drops near 0
  (and on `reload`/`relaunch`).
* Startup ≤ 15 min (installs + `Agent.__init__` + model server), each decision ≤ 90 s, 9 h total.
* Notebook must write `/kaggle/working/agent.py`, then
  `from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer; GGAInferenceServer().run()`.

---

## 5. Execution plan on this branch

1. `scripts/research.py` — Kaggle client (list/pull/out/push/submit) driven from GitHub Actions.
2. `analysis/sources/` — extracted code of the top entries (this document).
3. `agent/agent.py` — our Tier-0…3 agent (pure Python, no notebook-only imports).
4. `submissions/a65-cognita/` — `notebook.ipynb` + `kernel-metadata.json`
   (attached: competition dataset, `dfranzen/pennyroyal-v253`, the two `dfranzen` model datasets).
5. `scripts/research.py push` → Kaggle runs it (9 h) → `submit` → private/public score.
6. Iterate: each candidate is a versioned kernel; scores are read back with `subs`.
