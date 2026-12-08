# Generalist gaming agent research

## Public notebook snapshot

`research/notebooks.json` records the first ten unpinned public-score entries on
Kaggle's score-sorted competition Code page as observed on 2026-12-08. Scores,
order, notebook versions and availability can change; these are not the top ten
private leaderboard solutions. Entries are not version-pinned.

The manually dispatched **Collect public notebook snapshot** GitHub Actions
workflow pulls each notebook and its metadata, available output files and
execution logs via Kaggle's API. It uploads them as an expiring Actions artifact,
not to Git. `report.json` and individual logs record failures; a failed job must
not be interpreted as a complete collection. API access, notebook outputs and
logs depend on permissions and availability. The collector does **not** download
attached competition data, datasets or models; their metadata must be inspected
and separately retrieved if permitted. Output pagination, size, disk and artifact
limits may also prevent a complete collection. Do not run downloaded code without
reviewing it. Respect each source's license and competition rules.

To run, configure a fresh `KAGGLE_API_TOKEN` repository Actions secret, then
manually dispatch the workflow on the branch containing it. Never commit tokens.
Competition membership and acceptance of its rules may be required for access.

No agent has been developed or submitted by this repository yet. A public score
above 0.588 is not guaranteed; competition submissions require a qualifying
notebook and an evaluation, which can take hours.
