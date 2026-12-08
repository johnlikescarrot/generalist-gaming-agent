"""v0 — the proven 0.429 public stack, unchanged.

Used to validate the push -> submission -> score pipeline end to end before any
of our own changes go in. Nothing is patched.
"""

SELFTEST = [
    "TwoTierAgent",
    "SYSTEM_PLAN",
    "GGAInferenceServer().run()",
]
