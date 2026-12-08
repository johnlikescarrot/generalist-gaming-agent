
# ===== cell 0 =====
# GGA 0.388 | Stateful Thinking Coach + Fast Actor

Two runs of this exact notebook scored **0.374 and 0.388** on the public board (one run varies by about 0.01-0.015).

It is the public Qwen3.8-Flash-Next stack (fast actor + background coach + sample-game solvers; credits in the cells
below) with a much stronger coach:

| Change | What it does |
|---|---|
| Thinking coach | 2000 reasoning tokens per coach call instead of none |
| Stateful coach | one prefix-cached conversation per game that keeps the coach's own reasoning (64k context, trimmed back to the last exchanges), so it builds on what it already worked out instead of starting over every call |
| Coach journal | its recent replies (screen, score, rules learned, plan) are its memory of the game; the actor gets longer notes |
| Change image + game-over frame | coach requests show which pixels changed between the last two screenshots, and the frame before the last scene change (game over, level change) |
| Genre tactics | idle, tower defence, 2048-like, racing, puzzle, card-game and tutorial tips in the coach prompt |
| Probe gate | blind menu and unstick probes mostly limited to the first 15 s and to screens the coach reads as a menu, pause or game over |
| Controllers | in fast real-time games the coach can write a small Python controller that plays every 0.2 s between its replies (after AutoPILOT, Zhao et al. 2026) |

The stateful coach, the change image and the game-over frame follow Daniel Franzen's ARC-AGI-3 write-up. The stack
it builds on: nihilisticneuralnet (QwenFN agent), lightningv08 (background coach), ozertuu (v10 stack and SGLang
cache), kozykappa (0.360 stack), Elias T.-H. Shieh (probe list), Tong Hui Kang (sample-game solvers) and dfranzen
(model and serving stack). Thank you all.

If this helps you, an upvote is appreciated.
# ===== cell 1 =====
> **v10 Update (0.360 Stack + Fast SM120 Cache):** Incorporates the verified **0.360** v2 stack ([kozykappa/lb-0-327-generalist-gaming-agent](https://www.kaggle.com/code/kozykappa/lb-0-327-generalist-gaming-agent): game-area crop, 1.5s program commit window, off-by-one input attribution fix, `ACT_SECONDS=0.25`) combined with our public prebuilt SGLang + SM120 cache (`ozertuu/gga-sglang-cache-builder`) for ~6.5 min startup.

# GGA: Qwen3.8-Flash-Next stack, v2 (game-area crop, program commit, correct input feedback)

Built on the 0.339 public notebook (credits below); the sample-game solvers, the start step, the model server and
the background coach are unchanged. The sample games already score near the cap, so every change targets the
hidden games, which are also the whole private leaderboard.

| Change | Why |
|---|---|
| **Input feedback credited to the right command** | A reply takes effect at the next observation's grid point, so the screen change seen there was caused by the *previous* program. The old agent credited it to the command it had just sent: the "screen change" log, the "these inputs did nothing" warnings and the loop detector were all one reply off. |
| **Programs finish their timed part** (up to 1.5 s) | Replies come every ~0.4 s and each one replaced the running program, so anything the model planned after ~0.4 s ("move, then jump", "click, then buy") never ran. Now the agent replies `skip` while the timed part runs and asks the model again just before it ends; an open-ended final hold still gets replaced at once. A big screen change (game over, new level) cuts the wait. |
| **Game-area crop** | Many jam games draw a fixed-size canvas in the middle of a flat-coloured page (3 of the 4 sample games do). The model now sees just the game area, at native size or enlarged (up to 3x), instead of a shrunken copy inside the page, with fewer image tokens. Its 0-999 coordinates are mapped back onto that area. Off when the page around the game is not one flat colour. |
| **Prompt facts** | Programs run to their end; in grid / turn-based games one tap is one move (a held key moves once). |
| Actor slot 0.45 → 0.25 s, failed/empty reply repeats the last program that moved the screen, actor timeout 15 s, coach every 15 s | from the previous version (0.327) |

Inputs: competition data, `dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`. RTX Pro 6000, internet off. No Gemma.

---

# GGA 0.326: a start step, Qwen3.8-Flash-Next with a background coach, sample-game solvers, and what we measured

This version scored **0.326** on the public board (our submission 58885568, 2026-11-25).
Earlier versions of this notebook: 0.138 and 0.142 (Gemma 4 31B + our start step), 0.317 (the same + the sample-game solvers).

Each game goes to exactly one agent:
- the four sample games: **Tong Hui Kang's scripted pixel solvers** ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver), copied unchanged), picked by `obs.info["game_id"]` or the brief;
- every other game: **our start step** (pixel perception + the inputs the brief names, until the game leaves its opening screen) in front of the **QwenFN agent** by parthenos ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)), with **lightningv08's background coach** ([0.294 | Qwen3.8-Flash-Next 125B + Background Coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach)): the planner runs on a background thread, one request at a time, and replies older than 12 s of game time are dropped.
The model slot is one line (`MODEL_AGENT = QwenAgent`): any class with `step(obs, tools)`, `last_action` and `thought_s` fits.

**Read this before copying it:** the public board's 16 games include the 4 sample games; the private board (the final rank) has none of them.
The solvers lift only the public board and are worth nothing on the final rank.
Board reads of the same code differ by about 0.01 (0.314-0.325 for one stack, 0.138-0.145 for another), so 0.326 vs 0.318 (the same stack without the coach) is not yet a measured gain.

## Measured (2026-11-25)

| Change | Result |
|---|---|
| Gemma 4 31B + start step, rerun | board 0.138, 0.142 |
| + Tong Hui Kang's sample-game solvers | board 0.317 |
| Start step + QwenFN + solvers | board 0.318 (huikang's QwenFN + solvers without the start step: 0.314-0.325) |
| + lightningv08's background coach (this version) | board **0.326** |
| Start step on vs off, small Gemma (e4b) locally, 11 jam games, 2 min, 2 repeats | +0.18 capped mean (0.604 / 0.610 vs 0.365 / 0.496): the start step does work on games other than the sample games |
| RULES examples with X, Y instead of 500, 500 | board 0.097: null (a local small-Gemma test had said +0.14) |
| A perfect scripted off_line player with every action delayed after its frame | local 0.825 at 0 s, 0.259 at 0.4 s, 0.118 at 1.25 s: on real-time games reply latency costs most of the score |
| A smaller model for speed (Gemma 4 26B-A4B, 0.46 s vs 0.87 s per reply) | board 0.036 vs 0.091 for the 31B: faster is not better |
| Reading the score from a crop the model points at | local 54% exact vs 62% on the full frame: null |
| A restart handler that learns game-over screens and replays the start input | local 0.547 vs 0.547 (6 seeds, 7 games): null |
| A "think mode" when the game waits for input | detector fails: 37% of real-time games classed as waiting |
| A learned "game not running" classifier from cheap frame features (52 games, leave-one-game-out) | 0.785 accuracy vs 0.739 for "always playing": fails the 90% bar |
| Re-aiming the model's click target on the newest frame (1.25 s reply delay) | local 0.156 vs 0.177 without it: null |

It is a complete agent: save a version, then submit it.

# ===== cell 2 =====
# GGA: start step + any model agent + scripted sample-game solvers

Each game goes to exactly one agent.
The four sample games go to Tong Hui Kang's scripted pixel solvers ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver)).
Every other game goes to our start step (it clicks through title screens in code), then to the model agent in `MODEL_AGENT`.
The model agent here is nihilisticneuralnet's QwenFN planner/actor ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)) on dfranzen's Qwen3.8-Flash-Next serving stack, unchanged.

# ===== cell 3 =====
## Credit: the general agent

The general agent for the hidden games, and the cells that set it up, serve it, play a sample game and submit, are
from **[GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent?scriptVersionId=373376666)** by **nihilisticneuralnet** (Version 4), used unchanged apart from a source
comment at the top of each cell and the play cell driving the base agent directly. That notebook in turn reuses
dfranzen's Qwen3.8-Flash-Next serving stack from the ARC-AGI-3 milestone-2 solution (built on Tufa Labs' Duck
harness). The scripted solvers for the four sample games and the routing agent are this notebook's own.
# ===== cell 4 =====
# GGA: Qwen3.8-Flash-Next planner/actor agent

Planner/actor agent served by **Qwen3.8-Flash-Next** (125B MoE, 6B active) through the Pennyroyal SGLang fork
(v2.5.3) with the albucino MTP drafter. This is the stack from dfranzen's ARC-AGI-3 milestone-2 solution (built
on Tufa Labs' Duck harness); its install and launch code is reused unchanged except for sizing and the interpreter.

**Startup:** the server installs and loads in the background while Chromium installs. The serve cell waits for it
until 12.5 min after notebook start, then serves regardless (limit: 15 min); until the model answers, the agent
plays cheap scripted probes. If the server dies mid-run it is relaunched (up to twice). Log: `/kaggle/working/serve.log`.

# ===== cell 5 =====
## 1. Config and common setup
# ===== cell 7 =====
## 2. Launch Qwen3.8-Flash-Next (SGLang, background)
# ===== cell 9 =====
## 3. Model backends
# ===== cell 11 =====
## 4. The agent
# ===== cell 12 =====
## Background coach (from lightningv08)

The planner ("coach") runs in the background, as in lightningv08's notebook
[0.294 Qwen3.8-Flash-Next 125B background coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach).
Only one coach request is outstanding at a time; the actor keeps acting on every step while it runs.
A coach reply goes into the actor's notes; the actor still sees the current frame, so a stale menu hint meets a fresh screen.
A reply that lands more than 12 s of game time after its request started is discarded.
The coach's own ACT line is not executed.
Everything else in this notebook is gga-qwen-start unchanged.

# ===== cell 20 =====
## Scripted solvers (sample games)

Each solver reads only the screenshot (numpy and PIL) and answers in milliseconds; each scores at or near 1.0 across
seeds in local 10-minute runs.

| File | Game |
|---|---|
| `dispatch.py` | Picks the solver for a game, or the fallback agent for any other game |
| `asteroid_capitalist.py` | Shooter: dodges by simulating the ship's physics, leads its shots, recognises and fits the boss |
| `blarglike.py` | Grid dungeon: reads the tiles and battery, plans flower catches over their random steps |
| `cavebots.py` | Seals the Core in a pocket whose attack stop cells stay on the grass, rebuilds the plug, flees a breach |
| `off_line.py` | Plans arrow-key moves around the falling squares, its speed rule checked against measured falls |
| `generic.py` | Fallback when no other agent is given (local runs) |
| `scripted_agent.py` | The scripted solvers alone, as an agent file for the smoke play |
# ===== cell 30 =====
## The agent

The router: sample games to their solver, every other game to the start step + model agent.

# ===== cell 32 =====
## 6. Submit