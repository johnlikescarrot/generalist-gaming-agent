# c03_live_tuned

The 0.429 backbone served from the prebuilt SGLang cache, plus the structural guards that several top entries added independently (V34_DRAG_FIX: native drag(x,y,x2,y2) with a distance-scaled commit window, scroll(dy=0) guard; TURN_LIVE_FRAMES=3 auto-exit from turn mode back to the fast actor when unprompted motion persists; guarded COACH_THINK_FAST). On top of that, a tighter turn loop: shorter settle (0.7 s / 2.5 s cap) and a shorter resend period (0.8 s) so more turns fit into a 10-minute episode and continuous holds do not lapse between replies.

Base: `ozertuu__gga-sglang-cache-builder`

## Knobs changed

- `TURN_SETTLE_S` = `0.7`
- `TURN_SETTLE_MAX_S` = `2.5`
- `CTL_RESEND_S` = `0.8`

## Risk

`ozertuu/gga-sglang-cache-builder` builds the SGLang cache inside the notebook
(`SERVE_AT_S = 14.0 min`) and has no public score of its own -- its parent is the
0.429 stack. If cache construction overruns the 15-minute startup budget the
server starts late and the agent plays scripted probes. Ship only after c01/c02
establish a baseline.

## Priority

1. `c01_baseline_0429` - proven 0.429 stack (pipeline baseline)
2. `c02_turn_tuned` - same stack, tighter turn loop
3. `c03_live_tuned` - structural guards + tighter turn loop (higher upside, startup risk)
