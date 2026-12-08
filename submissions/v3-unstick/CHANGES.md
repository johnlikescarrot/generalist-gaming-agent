# v3-unstick

Baseline: `ozertuu/gga-agent-0-429` (public 0.429). Verbatim copy: `../baseline-v1/`.

## Diff (three additive hunks, one cell)

| # | Where | Change |
|---|---|---|
| 1 | after `COACH_STALE_S` | `GAME_OVER_AFTER_S = 20.0`, `GAME_OVER_PROBE_EVERY_S = 8.0` |
| 2 | after `self.win_active = 0.0` | record `self._last_move_el = el` whenever the screen moved |
| 3 | before the unstick branch | if frozen for `GAME_OVER_AFTER_S` game seconds, `skip` unless a probe is due |

Prompts, model server sizing, coach cadence, controller, crop, sample-game solvers and the serve
cell are byte-identical to the baseline. Only code cell 13 (0-based) differs; a provenance note is
prepended.

## Rationale

The four sample games already score near the cap, so the private half (28 unseen games) decides the
result. On a screen that cannot change, the baseline still calls the actor every step and runs
unstick probes every other step; that work buys nothing and competes for the single model server
with games that are still live. The throttle keeps one probe every 8 s of game time, so a restart
button is still discovered, and `skip` replaces no running input.

## Verification

* all 21 code cells parse (`ast.parse` after stripping magics);
* `diff` against the baseline touches only the hunks above;
* no new dependency, no extra startup work, GPU/internet flags unchanged.
