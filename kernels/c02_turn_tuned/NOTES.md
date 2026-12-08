# c02_turn_tuned

Same 0.429 stack with a tighter turn-mode loop: the coach's move is followed by a shorter settle window (0.7 s, capped at 2.5 s) so more turns fit into each game's 10 minutes, and a shorter resend period for unchanged controller commands (0.8 s) keeps continuous holds alive between replies. O.429 shows turn-mode latency dominates score on turn-based games (top entry measured 25.9% at 1.25s reply delay vs 82.5% at 0s).

Base: `ozertuu__gga-agent-0-429`

## Knobs changed

- `TURN_SETTLE_S` = `0.7`
- `TURN_SETTLE_MAX_S` = `2.5`
- `CTL_RESEND_S` = `0.8`
