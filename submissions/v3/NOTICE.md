# GGA v3 — adaptive turn mode + merge controller + exploration guard

Derived from the public notebook `ozertuu/gga-agent-0-429` (public best 0.429), whose header credits
kindasomethin, areebbb, evgendvorkin, kozykappa, lightningv08, dennis6886, dosjannazirbayev,
nihilisticneuralnet, dfranzen and huikang. Those cells are copied verbatim; upstream licenses apply.

`scripts/build_v3.py` regenerates the notebook from `submissions/baseline-v1`. The three added layers are
guarded and fail back to the 0.429 policy. No score is claimed until Kaggle returns one.
