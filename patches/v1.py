"""v1 — coach cadence: a fresh plan more often (15 s -> 12 s, min gap 6 s -> 5 s).

Rationale: the private board is 16 *hidden* games, and the single biggest
documented weakness of the public stack on unseen games is stale planning
(COACH_STALE_S drops replies older than 75 s of game time, and PLAN_EVERY_S=15
means a rule discovered at t=20 s is applied from t=35 s). The coach runs on
its own SGLang slot (max_running_requests=2) so a shorter period costs the
actor nothing. The actor's own slot (ACT_SECONDS) is untouched, so the
determinism of the reply cadence is preserved.
"""

OLD = "ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0"
NEW = "ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=12.0, PLAN_MIN_GAP_S=5.0"

ADD_ACT = """
- Switch input families when one stops working: if two replies of keys changed nothing on screen, try the pointer (click the thing you want); if two clicks changed nothing, try keys or a drag. Jam games are inconsistent about which one they listen to.
"""

SELFTEST = [NEW, "Switch input families when one stops working"]
FORBID = [OLD]


def apply(cells, kinds):
    hits = 0
    for i, src in list(cells.items()):
        if OLD in src:
            cells[i] = src.replace(OLD, NEW)
            hits += 1
    assert hits == 1, f"coach timing line found {hits} times"

    # append one robustness line to the actor's system prompt
    marker = "Reply with ONE line of commands and nothing else."
    hits = 0
    for i, src in list(cells.items()):
        if marker in src and "SYSTEM_ACT =" in src:
            cells[i] = src.replace(marker, ADD_ACT.strip() + "\n" + marker, 1)
            hits += 1
    assert hits == 1, f"SYSTEM_ACT marker found {hits} times"
    return cells
