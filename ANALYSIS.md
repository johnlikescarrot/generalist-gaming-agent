# GGA top-entry analysis

The point-in-time public-score ranking and cross-entry technical review are maintained in [docs/top-entry-research.md](docs/top-entry-research.md). It covers the ten highest entries surfaced in the 2026-12-08 score-descending Code tab, their shared Qwen/SGLang coach–actor lineage, per-entry public descriptions, timing/control lessons, score-variance caveats, and the limits of the available evidence.

For an up-to-date source notebook inventory, manually run **Actions → Collect top GGA notebook entries**. Its seven-day artifact includes each successfully downloaded notebook, metadata, latest output files, SHA-256 manifest, API logs, and generated `analysis.md` / `analysis.json` files. The analyzer's cell/import/keyword counts are heuristics for navigation; they are not semantic proof or a Kaggle score evaluation.

A recent Actions run returned zero code rows after Kaggle responded HTTP 429 (rate limit); see `collection/report.json` and `top10/ERROR.txt`. Do not loop retries. The collection workflows now use backoff and the archive route, but a successful artifact is still required for source-level analysis. A full copy of every attached input, model weight, historical run log, or access-restricted source is not available through the standard Kaggle CLI. No score above 0.588 is claimed.

After a successful archive, `process-top10.yml` can statically compare the best/latest notebooks and build a private, provenance-recorded safety baseline. Its heuristic feature detector is a navigation aid, not evidence that a change improves score; the generated candidate has no measured score until Kaggle reruns it.
