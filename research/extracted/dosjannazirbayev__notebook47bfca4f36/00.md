# GGA v34 (PRIVATE): Verified Multi-Genre Upgrade on v32 (0.401) Backbone

Built from 11-genre A/B trace analysis of v32 vs v33:
- **Coach Thinking (`V34_ADAPTIVE_THINK`, `V34_COACH_CACHE_FB`)**: Keeps `COACH_THINK=2000` / `PLAN_MAX_TOKENS=1000` (eliminating 32s blowups), uses `COACH_THINK_FAST=1300` on ALL `MODE: turns` moves after turn 1 (even before first score) and healthy controller checks, plus fast structured fallback.
- **Controller v2 + Phase 2 Skills (`V34_CTL_V2`)**: Bulletproof `def control(s):` extraction even when `CODE:` prefix is omitted; fast `ctl_motion_mask`; moving-color palette; 3-frame pre-flight `trial()` with safe rollback; `s.color`, `s.vel`, `s.lead`, `s.box`, `s.row_x`, `s.grid`, `s.bfs`, **`s.dodge`**, **`s.steer`**, **`s.rot_steer`**; no-stutter continuous-hold rule.
- **Turn Mode v3 (`V34_TURNS_V3`)**: Fast settle (`0.6s`/`2.5s`, 2 still ticks), half-token `NOW+CHANGES` images, safe keyboard turns (guarding 2048 live), animation-safe 210ms tap spacing for turn-mode multi-taps, 1-shot rule for physics/golf/card turns, and hard live bailout.
- **Native Drag Fix (`V34_DRAG_FIX`)**: Fixes GGA `drag(x, y, x2, y2)` contract + commit window + `scroll(dy=0)` guard.
- **Menu Hijack Fix (`V34_FAST_START`) + `on_reload` Fix**: Hard cap on `StartStepAgent` (never hijacks live gameplay after 10s when not a menu; max 2 repeat tries on `self.worked`; max 5 initial tries; static opening check).
- **Strict Score Parser & Cycle Detector (`V34_SCORE_STAGNATION`, `V34_CYCLE_LOOP`)**: Ignores `Hole 1 of 10` / `P6/6` / `Floor: 300`, prioritizes real score keywords, disables false stagnation in active turns mode, and detects period-2/3 screen+command cycles.
