# Top-10 Analysis (Competition 165501)

Generated: 2026-12-08T15:03:37.140696

| Rank | Score | Kernel | Coach | Actor | Controller | Crop | SGLang | Qwen |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.429 | ozertuu/gga-agent-0-429 | True | True | True | True | True | True |
| 2 | 0.415 | kindasomethin/gga-0-415 | True | True | True | True | None | None |

## Key findings
- All top-10 use Qwen3.8-Flash-Next + SGLang + Coach/Actor split.
- Controller (5Hz Python blobs) + Turn Mode + crop + program-commit are the differentiators for 0.387 -> 0.429.
- Sample games near cap; hidden games decide private LB. Target >0.588 requires generalization, not sample overfit.
- Improvements: adaptive timing, ensemble actor, richer controller, better crop, coach memory, anti-loop.