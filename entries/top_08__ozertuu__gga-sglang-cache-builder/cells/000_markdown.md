# GGA Generalist Agent + SGLang Prebuilt Cache (Pure 0.429+ · Turn-Live Guard + Fast Follow-up)

Built on our **`0.429` (`gga-agent-0-351` V21)** Turn-Mode v2 backbone (`PROBE_OPEN_S=15`, `START_PATIENCE_S=10`, `TURN_SETTLE_S=0.8/3.0`, `COACH_THINK=2000`, `CTL_COACH`) with:
1. `V34_DRAG_FIX`, `V34_COACH_CACHE_FB`, `on_reload()` + `InputState`, markdown/case-insensitive `_read_advice()`/`_pick_line()`, `plan_stale_scene`, and 4-aspect+`plan` warmup.
2. `TURN_LIVE_FRAMES = 3`: auto-exits `Turn Mode` back to the Fast Actor when unprompted pixel motion persists for 3 consecutive frames past `TURN_QUIET_S`.
3. Guarded `COACH_THINK_FAST = 1300`: speeds up routine follow-up turns when prior turns finished with headroom, retaining `2000` for first turns, warnings, and scene changes.
