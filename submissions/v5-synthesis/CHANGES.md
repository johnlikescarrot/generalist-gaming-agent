# v5-synthesis — top-10 synthesis on the 0.429 backbone (target > 0.588)

Base: `submissions/v4-synthesis/` (which itself is `ozertuu/gga-agent-0-429` public 0.429 + v3-unstick throttle + score-stagnation + endgame + cycle warning). Verbatim 0.429 copy remains in `../baseline-v1/`.

Rebuild the exact checked-in notebook with `python scripts/build_v5_synthesis.py`; verify without writing with `python scripts/build_v5_synthesis.py --check`. The builder applies 22 hash-pinned line patches from v4 to the QwenAgent code cell and verifies both the cell and final notebook SHA-256 values.

## What v5 adds on top of v4 (additive, guarded by flags)

| # | Change | Source (top-10 evidence) | Rationale |
|---|---|---|---|
| 1 | Reflection / failure lessons (`REFLECT` field, injected into actor+planner prompts) | #7 goodpjw2008 (0.388) reflection/failure notes | Unseen games: carry forward what ended a run so the next attempt changes strategy instead of repeating it. |
| 2 | Robust coach field parsing (markdown/bold tolerant) | #7 goodpjw2008 | Prevents silently dropping coach PLAN/ACT when formatting varies. |
| 3 | Stall recovery B7 with guards (use fresh pending coach ACT once when frozen/looping; same-crop, same-screen, not-a-noop, fresh) | #7 goodpjw2008 + #9 areebbb coach-gating guards | Uses coach advice when the actor is stuck, but never applies stale/mismatched advice. |
| 4 | Stall frame pair (earlier + NOW) for the actor when stuck | #7 goodpjw2008 | Gives the fast actor visual evidence of what changed / didn't change. |
| 5 | Controller quiet timeout 15s (instead of 5s) | #7 goodpjw2008 | Avoids killing a controller that is legitimately waiting for a slow game state. |
| 6 | Controller auto-resume after transient scene change (hit flash/shake) when the game area returns | #7 goodpjw2008 | Keeps real-time control alive across harmless visual flashes. |
| 7 | Turn-live handoff: after 4 live frames in turn-wait, release to fast actor | #10 dennis6886 (0.386) + #5 flexonafft | Prevents skipping while the game is still animating after a turn. |
| 8 | Turn settle kept at the **verified winning values** (`TURN_SETTLE_S=0.8`, `TURN_SETTLE_MAX_S=3.0`) | #1 ozertuu 0.429 delta over #2 (`docs/deltas.md`) | An earlier draft of this candidate used the older 1.2/4.0 from #2/#5, but #1's measured +0.014 delta (0.415 → 0.429) explicitly tightened these to 0.8/3.0; 1.2 s wastes a grid point per turn. Restored 2026-12-10. |

## Kept from v4

- v3-unstick frozen-screen throttle (probe every 8s after 20s no motion).
- Score-stagnation warning (peak score memory, 45s no rise).
- Endgame urgency note (last 60s: maximise peak; score is max reading).
- Period-2 cycle warning.
- Strict numeric SCORE parsing + peak memory.

## Safety / compatibility

- All new behavior is guarded by `OURS_*` flags or additive `getattr`/`try`-safe paths.
- No new dependencies, no new datasets/models, no internet, no GPU/shape changes.
- Model server, cache builder, sample-game solvers, and environment remain identical to the 0.429 baseline.
- Only the agent code cell was modified; all code cells parse (`ast.parse`).

## Validation

- `python scripts/build_v5_synthesis.py --check` reproduced the checked-in notebook byte-for-byte from v4 plus the pinned cell patch manifest.
- `ast.parse` passed for every code cell in the notebook.
- Key feature strings present (reflection, stall guards, ctl resume/quiet, turn handoff, v4 guards).
