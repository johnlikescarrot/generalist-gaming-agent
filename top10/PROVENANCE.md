# Top-10 corpus provenance

- Competition: `generalist-gaming-agent` (165501)
- Ranking: Kaggle public Code tab, `scoreDescending`, excluding non-accessed data sources
- Initial successful GitHub Actions run: `48092002590`
- Initial source branch: `arena/57e6c47b-generalist-gaming-agent`
- Initial snapshot commit: `2309e64e19ec56d0c83aefd3c8687c1338e2f57e`
- Imported into this branch for consolidated analysis and completion
- Completion workflow: `.github/workflows/complete-top10.yml`
- Completion script: `scripts/complete_top10_bundle.py`

The initial bundle contains outputs for all ten entries and notebook sources for
seven. Entries 4, 5, 6, and 8 encountered Kaggle HTTP 429 responses during the
initial source pull. The completion workflow performs paced, resumable
source-only pulls for those entries and updates `index.json`,
`COMPLETENESS.json`, and `COMPLETENESS.md`.

No Kaggle credential is stored in this bundle. Attached model weights and large
input datasets are referenced by `kernel-metadata.json`, not duplicated.
