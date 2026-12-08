# Generalist Gaming Agent — Top 10 Code Audit

Generated: `2026-12-08T15:14:45.650910+00:00`

Source: Kaggle public Code tab sorted by public score descending. The downloader uses the official Kaggle API and saves source, input-source manifests, every paginated output, and persisted logs for each entry.

## Ranked entries

| Rank | Kernel | Public score signals | Votes | Source | Outputs | Architecture signals |
|---:|---|---:|---:|---:|---:|---|
| 1 | [ozertuu/gga-agent-0-429](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) | 0.429, 0.429, 0.387 | 177 | 2 files / 5606 lines | 0 files / 0.0 MB | async/coach, temporal frames, controller/codegen, recovery, sample solvers |
| 2 | [kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode](https://www.kaggle.com/code/kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode) | 0.415, 0.200, 0.360 | 84 | 2 files / 5424 lines | 0 files / 0.0 MB | async/coach, temporal frames, controller/codegen, recovery, sample solvers |
| 3 | [shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin](https://www.kaggle.com/code/shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin) | 0.399 | 12 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 4 | [dosjannazirbayev/notebook47bfca4f36](https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36) | not in title/markdown | 28 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 5 | [flexonafft/qwen-you-have-10-minutes-gga](https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga) | not in title/markdown | 70 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 6 | [kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor](https://www.kaggle.com/code/kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor) | 0.388 | 140 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 7 | [goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388](https://www.kaggle.com/code/goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388) | 0.388 | 1 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 8 | [ozertuu/gga-sglang-cache-builder](https://www.kaggle.com/code/ozertuu/gga-sglang-cache-builder) | not in title/markdown | 10 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 9 | [areebbb/gga-0-387-when-should-an-agent-ignore-its-coach](https://www.kaggle.com/code/areebbb/gga-0-387-when-should-an-agent-ignore-its-coach) | 0.387 | 69 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |
| 10 | [dennis6886/gga-agent-qwen-actor-and-background-coach](https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach) | not in title/markdown | 66 | 0 files / 0 lines | 0 files / 0.0 MB | baseline |

## Cross-entry findings

1. **The strong public cluster is a Qwen actor plus background coach.** The recurring stack is Qwen3.8-Flash-Next on SGLang/Pennyroyal with an MTP drafter, compact JSON actions, and asynchronous planning. This is the strongest transferable baseline in the downloaded set.
2. **Latency is the central bottleneck.** The harness decides every 200 ms. Notebooks that block on a VLM lose control cadence; the better designs use `sequence`, `skip`, fast CV reflexes, or non-blocking coach threads.
3. **Temporal perception matters.** Frame history/diffs, motion trails, and stateful notes appear in the improved variants and directly address velocity-blind single-frame actors.
4. **Recovery and lifecycle handling separate robust agents.** Menu detection, frozen-screen recovery, reload/relaunch handling, and per-game reset logic are essential because one `Agent` instance plays all 32 games.
5. **Sample-game solvers can overfit the public split.** Four practice games are included in the 16-game public average. Hardcoded solvers may raise public score without improving the 16 hidden private games, so the final candidate should keep sample solvers optional and preserve a generalist path.
6. **Controller generation needs verification.** Several entries synthesize Python controllers. AST restrictions, shadow execution on recent frames, latency budgets, and automatic ejection on scene changes are necessary to avoid brittle blind input loops.

## Candidate design

- Keep a deterministic sub-25 ms reflex layer active at every decision point.
- Use a fast non-thinking VLM actor only when the reflex layer is uncertain.
- Run the thinking coach asynchronously and gate stale advice during high-motion play.
- Encode motion from `obs.frames`/`obs.history` into one actor image to limit visual-token cost.
- Maintain a causal action ledger, stall telemetry, and reload-safe per-game state.
- Shadow-verify generated controllers before promotion and eject on scene shift, freeze, score stagnation, exception, or latency spike.
- Submit multiple controlled variants and rank them only by official Kaggle score.

## Artifact layout

```text
entries/<rank>-<owner>-<slug>/
  source/                  # notebook/script + kernel-metadata.json
  inputs/manifest.json     # competition/dataset/model/kernel input sources
  output/                  # every paginated output file + persisted .log
  errors.json              # per-entry failures, if any
```
