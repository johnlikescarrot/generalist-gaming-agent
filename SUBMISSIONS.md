# Submission ledger (organised by score, descending)

| Score | Notebook / kernel | PR | Status |
|---|---|---|---|
| 0.588 | leaderboard #1 (dfranzen, private) | — | target to beat |
| 0.429 | ozertuu/gga-agent-0-429 (public best) | — | baseline (#1 base for v1) |
| 0.415 | kindasomethin/gga-0-415-thinking-coach-fast-actor-turn-mode | — | reference |
| 0.410 | shoryakumarmishra/gga-rebuild-0-399-credited-kindasomethin | — | reference |
| 0.401 | dosjannazirbayev/notebook47bfca4f36 | — | reference (V34 parts ported selectively) |
| 0.392 | flexonafft/qwen-you-have-10-minutes-gga | — | reference (turn-live ported) |
| 0.388 | kindasomethin/gga-0-388-stateful-thinking-coach-fast-actor | — | reference |
| 0.388 | goodpjw2008/gga-coach-agent-fixes-noise-a-b-lb-0-388 | — | reference (OURS fixes ported) |
| 0.387 | ozertuu/gga-sglang-cache-builder | — | reference (backend/adaptive-think ported, bugs fixed) |
| 0.387 | areebbb/gga-0-387-when-should-an-agent-ignore-its-coach | — | reference (stall guards ported via #7 B7) |
| 0.386 | dennis6886/gga-agent-qwen-actor-and-background-coach | — | reference (handoff ported) |
| pending | submissions/v1/gga-improved-v1.ipynb (this repo) | this PR | push+submit via GH Actions; score ~6 h after submit |

## This repo's PRs

- #5 pipeline (download-top10 + push/submit workflows) — merged
- #7 workflows commit-back — merged
- #10 kaggle==1.7.4.5 pin (superseded by #16) — merged
- #12 download log capture — merged
- #15 probe pipefail fix — merged
- #16 kaggle==2.2.5 KGAT auth — merged
- #19 429 backoff + snapshot fallback — merged
- this PR: top-10 bundle (bot commit) + v1 synthesis notebook + analysis
