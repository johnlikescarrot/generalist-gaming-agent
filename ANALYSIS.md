# Analysis — top-10 comparison (competition 165501)

Generated: 2026-12-08T15:07:08.051324+00:00

Source: `top10/index.json` (downloaded via GitHub Actions) or
`research/notebooks.json` snapshot when no download is present.

| Rank | Score | Kernel | Cells | Code lines | Server run | agent.py | Tools |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.429 | ozertuu/gga-agent-0-429 | None | None | None | None |  |
| 2 | 0.415 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode | None | None | None | None |  |
| 3 | 0.41 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin | None | None | None | None |  |
| 4 | 0.401 | dosjannazirbayev/notebook47bfca4f36 | None | None | None | None |  |
| 5 | 0.392 | flexonafft/qwen-you-have-10-minutes-gga | None | None | None | None |  |
| 6 | 0.388 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor | None | None | None | None |  |
| 7 | 0.388 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 | None | None | None | None |  |
| 8 | 0.387 | ozertuu/gga-sglang-cache-builder | None | None | None | None |  |
| 9 | 0.387 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | None | None | None | None |  |
| 10 | 0.386 | dennis6886/gga-agent-qwen-actor-and-background-coach | None | None | None | None |  |

## Key constants per entry (matched keywords)

### #1 ozertuu/gga-agent-0-429 — score 0.429
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #2 kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode — score 0.415
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #3 shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin — score 0.41
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #4 dosjannazirbayev/notebook47bfca4f36 — score 0.401
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #5 flexonafft/qwen-you-have-10-minutes-gga — score 0.392
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #6 kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor — score 0.388
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #7 goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 — score 0.388
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #8 ozertuu/gga-sglang-cache-builder — score 0.387
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #9 areebbb/gga-0-387-when-should-an-agent-ignore-its-coach — score 0.387
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

### #10 dennis6886/gga-agent-qwen-actor-and-background-coach — score 0.386
- (no constants extracted — see raw notebook)
- pull_errors: `snapshot only (run download-top10 first)`

## Verified patterns (all top-10 share one lineage)
- Qwen3.8-Flash-Next (W4A16 AutoRound + MTP drafter) via SGLang.
- Stateful background thinking coach + fast 1-image actor.
- Program-commit window (~1.5 s) + game-area crop + turn-mode guards.
- Python closed-loop controller (`ctl`) acting every ~0.2 s between model replies.
- Sample games near cap: hidden-game generalisation decides private LB.
- Target >0.588 needs generalisation gains, not sample overfit.
- Deltas to verify per version: coach cadence/context, actor slot, commit window,
  turn settle, controller features, crop/HUD routing, sample-game solvers.
