# GGA 0.388 | Stateful Thinking Coach + Fast Actor

Two runs of this exact notebook scored **0.374 and 0.388** on the public board (one run varies by about 0.01-0.015).

It is the public Qwen3.8-Flash-Next stack (fast actor + background coach + sample-game solvers; credits in the cells
below) with a much stronger coach:

| Change | What it does |
|---|---|
| Thinking coach | 2000 reasoning tokens per coach call instead of none |
| Stateful coach | one prefix-cached conversation per game that keeps the coach's own reasoning (64k context, trimmed back to the last exchanges), so it builds on what it already worked out instead of starting over every call |
| Coach journal | its recent replies (screen, score, rules learned, plan) are its memory of the game; the actor gets longer notes |
| Change image + game-over frame | coach requests show which pixels changed between the last two screenshots, and the frame before the last scene change (game over, level change) |
| Genre tactics | idle, tower defence, 2048-like, racing, puzzle, card-game and tutorial tips in the coach prompt |
| Probe gate | blind menu and unstick probes mostly limited to the first 15 s and to screens the coach reads as a menu, pause or game over |
| Controllers | in fast real-time games the coach can write a small Python controller that plays every 0.2 s between its replies (after AutoPILOT, Zhao et al. 2026) |

The stateful coach, the change image and the game-over frame follow Daniel Franzen's ARC-AGI-3 write-up. The stack
it builds on: nihilisticneuralnet (QwenFN agent), lightningv08 (background coach), ozertuu (v10 stack and SGLang
cache), kozykappa (0.360 stack), Elias T.-H. Shieh (probe list), Tong Hui Kang (sample-game solvers) and dfranzen
(model and serving stack). Thank you all.

If this helps you, an upvote is appreciated.