# Candidate changes

The checked-in `gga_submission.ipynb` is built reproducibly from the public 0.429 notebook at `entries/top_01__ozertuu__gga-agent-0-429/notebook.ipynb` with two narrowly scoped patches:

- **V43 turn-live bailout:** after a turn-mode action, four consecutive moving frames release the turn hold and hand control back to the fast actor. The V43 author reported a 0.343 → 0.392 improvement on their own baseline; that measurement is not a score for this combined candidate.
- **V34 bounded replay:** cap instant turn-mode action replays at six, and stop replaying if the screen is moving autonomously or the game has entered live control.

Rebuild and verify with `python ci/build_candidate.py`; check exact reproducibility with `python ci/build_candidate.py --check`. The candidate has **not** been scored on Kaggle. Its score is unknown, and no claim is made that it exceeds 0.588.
