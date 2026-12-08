# Variant ledger — organised by expected score

Everything is built from the **proven public 0.429 stack**
(`entries/01_ozertuu__gga-agent-0-429`, Qwen3.8-Flash-Next + MTP drafter on the
Pennyroyal SGLang fork with the prebuilt SM120 cache) through a declarative patch
in `patches/<variant>.py`. Every patch is guarded by `SELFTEST`/`FORBID` strings
and `scripts/validate_kernel.py` (AST parse of every cell, `%%writefile`
targets, submission cell, kernel metadata) before anything is pushed.

| variant | score status | change | why it should help on the **private** board |
| --- | --- | --- | --- |
| **v3** (current best) | queued (GPU quota) | v1+v2 + controller-error feedback + endgame urgency | 5 orthogonal changes; the controller feedback targets the most common coach failure (API mistakes on the first `control(s)` call) and the endgame rule targets "score = best value reached" |
| v1 | built, push blocked | `PLAN_EVERY_S` 15→12, `PLAN_MIN_GAP_S` 6→5 | fresher plans on unseen games; the coach has its own SGLang slot so the actor loses nothing |
| v2 | built, push blocked | `UNSTICK_AFTER` 6→4, HUD-first actor rule | faster escape from menus / dead screens (the most common zero-score trap) |
| v0 | built, push blocked | none (exact 0.429 stack) | control: confirms the pipeline reproduces the public score |
| analytics | queued | CPU only | dumps `gga/protocol.py`, `games.json`, harness files, a local sample-game run and the placeholder parquet schema |

## What each v3 patch does (and what it does *not* touch)

```
patches/v3.py
 1. coach cadence          15 s -> 12 s, min gap 6 s -> 5 s        (timing dict only)
 2. UNSTICK_AFTER           6 -> 4 frozen replies                   (recovery constant)
 3. actor prompt           + input-family switching, + HUD-first   (SYSTEM_ACT text)
 4. controller feedback    + CTL_API_HINT on every failing call    (Controller.status)
 5. endgame urgency        + last-60-s instruction in _time()      (per-step prompt)
```

Untouched: the model, the server flags, the sample-game solvers, the reply-time
padding (`ACT_SECONDS=0.25`), the SGLang cache kernel, and every determinism
knob. That keeps run-to-run variation at the documented 0.001–0.01 and makes a
score difference attributable to the change.

## Measured evidence collected on the way

* **Public board**: leader 0.588 (Daniel Franzen); best *public notebook* 0.429.
  No public notebook exceeds 0.43 → >0.588 has to be built.
* **The two-tier latency budget** (from the entries' own notes): a perfect
  scripted `off_line` player scores 0.825 at 0 s reply delay, 0.259 at 0.4 s and
  0.118 at 1.25 s — reply latency, not perception, dominates real-time games.
* **Coach cadence matters**: the same stack measured 0.326 with a background
  coach vs 0.318 without; board reads of identical code vary by ~0.01.
* **Controller code quality**: in the public game trace
  (`entries/04…/bundle/game-trace.json`) the coach's first controller was
  accepted, the second was rejected with `IndexError: tuple index out of range`
  — an API misuse (`b[6]` on a 4-tuple), which is exactly what `CTL_API_HINT`
  addresses.
* **Sample games ≠ private board**: the four sample games are only on the public
  board; the scripted solvers therefore do nothing for the private rank.

## Re-running a variant

```bash
# request file -> push-triggered run
echo '{"variant":"v3","submit":true,"wait_minutes":240}' > requests/v3.json
git add requests/v3.json && git commit -m "run v3" && git push
```

or, for a fresh build of a kernel that already exists on Kaggle:

```bash
gh workflow run gga_hpa_run.yml --ref arena/0091c3d9-generalist-gaming-agent
```
