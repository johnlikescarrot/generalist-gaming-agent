# Submission ledger — organised by score (descending)

Scores are only written here from Kaggle's own records (`out/publish/status.json` from
`scripts/pipeline.py`). A pending row is a pushed, completed kernel version that has been
submitted and whose score has not landed yet (scores appear ~6 h after submission).

| Score | Candidate | Notebook | Status |
|---:|---|---|---|
| **0.588** | leaderboard #1 (Daniel Franzen) | — | target to beat (private notebook) |
| 0.505 | leaderboard #2 | — | reference |
| 0.494 | leaderboard #3 | — | reference |
| 0.429 | `ozertuu/gga-agent-0-429` | upstream backbone | reproduced as `submissions/baseline-v1` |
| 0.415 | `kindasomethin/gga-0-415-…-turn-mode` | public | analysed (diff in `analysis/`) |
| 0.410 | `shoryakumarmishra/gga-rebuild-0-399-…` | public | byte-identical policy to the 0.415 entry |
| 0.401 | `dosjannazirbayev/notebook47bfca4f36` | public | analysed (REFLECT, stall recovery, start cap) |
| 0.392 | `flexonafft/qwen-you-have-10-minutes-gga` | public | analysed (adaptive turn release) |
| 0.388 | `goodpjw2008/gga-coach-agent-fixes-noise` | public | **base of v4** |
| 0.388 | `kindasomethin/gga-0-388-stateful-…` | public | analysed |
| 0.386 | `dennis6886/gga-agent-qwen-actor-and-background-coach` | public | analysed (adaptive turn release) |
| pending | **v4** `sonnguyen10/gga-v4-fixes-plus` | `submissions/v4` | #7 fixes + adaptive turn / merge controller / exploration guard |
| pending | **v3** `sonnguyen10/gga-v3-adaptive` | `submissions/v3` | 0.429 backbone + the same three layers |
| pending | `baseline-v1` reproduction | `submissions/baseline-v1` | 0.429 stack, submitted for a control reading |

## How a candidate is submitted

`scripts/pipeline.py` (run in GitHub Actions via the `GGA run` workflow): push the notebook as a private
kernel with GPU, poll `kaggle kernels status` until the version completes, then
`kaggle competitions submit -c generalist-gaming-agent -k <ref> -v <version>`. Pushes are retried while
Kaggle's per-account GPU session cap is full (it is shared with concurrent work); results are committed
to `out/publish/`.

## Notes on scoring noise

The public board averages 16 games that include the four public sample games; the private board is the
other 16 games and decides the final rank. Public readings of identical code differ by ~0.01, so a single
public score is weak evidence. See `ANALYSIS.md` for the per-entry diff work this ledger is based on.
