# Status (2026-12-10)

## Done

* **Studied the whole repository and all ten top Code-tab entries.** Sources,
  metadata, outputs and logs are committed under `top10/`; flattened code under
  `analysis/extracted/`. Findings: `docs/study-top10.md`.
* **Found the real gap in the best public notebook** (0.429): its controller
  prompt tells the coach to call `s.lead(...)` and find colours by name, but its
  `CtlState` implements neither, so a compliant controller raises
  `AttributeError` and is rejected -> the agent degrades to the ~0.4 s actor.
* **Built `submissions/synth-v1`**: 0.429 base + dependency-closed merge of the
  donor's `CtlState` skills (+262 lines, 0 removed).
* **Three gates now pass** (they run in CI before any push):
  - 22/22 code cells parse;
  - all 2214 base agent lines still present, in order (insert-only merge proved);
  - 36 `self.<attr>` references all defined (attribute closure);
  - 22/22 merged-feature execution checks on a synthetic frame.
* **Ops channel working**: `.github/workflows/ops-7e4eea19.yml` +
  `.gga/ops/job.json` -> `scripts/push_candidate.py` (verify -> `kernels push` ->
  wait for the run -> `competitions submit` -> commit results back).

## In flight

* `sonnguyen10/synth-v1` push is queued behind the account's **2 concurrent
  batch GPU sessions**. The job waits (up to 300 min) for a slot, then submits
  the version that completes.
* Quota: 3/5 submissions used today; best measured score **0.403**.

## Known blocker for the 0.588 target

The leaderboard leader is 0.588. Public scores swing 0.001-0.01 between reruns of
the same version and the private half is 16 unseen games with no feedback. A
single verified delta on this lineage is expected to move the score within the
0.38-0.45 band, not to 0.588. Nothing above 0.403 is claimed until Kaggle reports
it (~6 h after the run completes).

## Repository note

New workflow files are not being registered by this repository's Actions right
now (`submit-synth.yml` never appeared in the workflows API although the repo has
push permission). The ops channel above already exists and works, so it is used.
