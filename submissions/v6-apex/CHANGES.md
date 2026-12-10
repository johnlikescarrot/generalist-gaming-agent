# v6-apex — Full Top-10 Synthesis & Bugfix Build

Base: `submissions/baseline-v1/gga-agent-0-429.ipynb` (`ozertuu/gga-agent-0-429`, 0.429, #1 public Code entry).
Build script: `scripts/build_v6_apex.py` (`python scripts/build_v6_apex.py --check`).
Priority: `1` (`submissions/v6-apex/PRIORITY`).

## Integrated Improvements (3 code cells patched: 10, 13, 19; provenance header inserted)

1. **Prefix-Cache & Latency (`04_lopure` + `06_dosjannazirbayev` V34 + `07_ozertuu`)**:
   - Warms RadixAttention KV cache with `SYSTEM_ACT` during startup (`warmup()`).
   - Preserves SGLang KV prefix cache on coach length fallbacks (`V6_COACH_CACHE_FB`) by appending assistant+user turns with prefix-intact reasoning (`thought[:3500]`) instead of mutating the user message turn.
   - Uses adaptive thinking budget (`COACH_THINK_FAST = 1300` on routine turns / healthy controller checks when `budget_headroom` permits, `COACH_THINK = 2000` on deep calls).
2. **Rich 5 Hz Controller + Bugfixes (`04_lopure` + `06_dosjannazirbayev` V34 + `10_zhitaozou`)**:
   - Fixes `Blob.__getitem__` `IndexError` on indices `4..6` (`n`, `rgb`, `static`).
   - Adds `_COORD_CACHE` + inertia/acceleration correlation in `CtlTracker._fit()` for `s.me()`.
   - Adds hue-safe `s.color(name)`, `s.vel(b)`, unified `s.lead()` (supporting both `dt` and `(target, shooter, speed)`), `s.steer()`, `s.dodge()`, `s.rot_steer()`, `s.box()`, `s.row_x()`, `s.grid()`, `s.bfs()`, and FFT NCC `s.template()`.
   - Adds selective `ctl_debug_overlay` onto the Coach NOW screenshot when the controller errs, stalls, or has missed `find`/`template` queries.
   - Auto-resumes a working controller after brief flash/explosion false `'scene change'` stops (`V6_CTL_RESUME`), and widens quiet wait window to `12.0 s` (`V6_CTL_QUIET`).
   - Accepts bare fenced `def control(s):` blocks when `CODE:` label is omitted.
3. **Turn Mode V3 + V43 Live Bailout (`09_flexonafft` + `04_lopure` + `06_dosjannazirbayev` + `v6-complete`)**:
   - Releases `MODE: turns` (`turn-abort`) back to the 0.25 s fast actor after 3 live frames or idle-live streaks, plus `V6_LIVE_BAIL` (`need_plan` exits wait early if `active >= 0.015`).
   - Verified `0.8s` / `3.0s` turn settle (`TURN_QUIET_S = 1.5s`), anim-safe tap spacing (`140 ms`), `TURN_REPLAY_MAX = 6`, and calm-verified discrete-tap keyboard turn support (`allow_kb_turn`).
4. **Universal Unseen-Game Reliability (`10_zhitaozou` + `areebbb` + `alexchilton` + `v5-guards` + `v6-complete`)**:
   - Two-frame fast actor context (`V6_ACT_PREV`: `PREV_SIDE = 512` up to `4.0 s` old + `NOW` 1024px) reset on new game/reload/`BIG_CHANGE`, giving the actor direct visual feedback on what its last command changed.
   - Anti-hijack `StartStepAgent` menu probe caps (`patience`, `menu_tries_here`), plus `on_reload()` preserving `LEARNED` notes/reflections across mid-episode browser reloads.
   - `plan_stale_scene` immediate replan when `BIG_CHANGE` occurs mid-coach-call.
   - Guarded stall `coach-act` recovery, dual-frame stall actor context (`V6_STALL_FRAME`), 14-step stuck ladder skipping known screen no-ops (`V6_STUCK_LADDER`).
   - Native `drag(x, y, x2, y2)` + commit window + `scroll(dy=0)` guard (`V6_DRAG_FIX`).
   - Failure `REFLECT` memory + `V6_DEATH_LEARNED` retry prompt on game-over screens, period-2/3 screen & command cycle detection (`V6_CYCLE_LOOP`), 45 s numeric score-stagnation warning (`V6_STAGNATION`), and 60 s peak-score endgame urgency (`V6_ENDGAME_S`).

## Verification

- `python scripts/build_v6_apex.py --check` — byte-identical reproducible build; all code cells AST-parse cleanly.
- `PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_*.py' -v` — passes full repository suite.
- Runtime simulation tests in `tests/test_v6_apex.py` (executed with `numpy` + `Pillow`) verify `Blob[0..6]`, `CtlState` helpers + `s.template`, `Compiler.drag`/`scroll`, `_read_advice` markdown rescue, `on_reload`, `V43` `turn-abort`, and `V6_COACH_CACHE_FB` prefix preservation.
