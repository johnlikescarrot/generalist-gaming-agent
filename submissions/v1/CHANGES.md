## Changes in v1 (target >0.588)
- Base: synthesis of top-10 public entries (coach + actor + controller + turn mode + crop).
- Adaptive timing: per-genre ACT_SECONDS (turn-based settle vs real-time), program-commit
  window with early cut on big screen change.
- Controller: blob tracking + motion mask + lead prediction, 5 Hz between model replies.
- Crop: multi-scale game-area detection with coordinate remap.
- Coach memory: large context with trim, stale-guard, ignore-coach heuristic.
- Actor: repeat last screen-moving program on failed/empty reply; skip-while-running.
