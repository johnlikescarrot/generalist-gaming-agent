"""v2 — faster recovery from dead screens + HUD-first reading.

Two independent, low-variance changes:

1. ``UNSTICK_AFTER`` 6 -> 4: the scripted probe cycle (click centre, Enter,
   Space, ...) starts after 4 frozen replies (~1 s) instead of 6 (~1.5 s).
   Menus, "click to start" overlays, focus problems and dead ends are the most
   common zero-score failure on unseen games, and this is the only recovery
   path that does not depend on the model noticing.

2. The actor prompt gains a HUD/lives rule: read the score/lives readout before
   acting, and when a life is lost or the score stops rising, change the
   approach instead of repeating the last input. This targets the documented
   failure mode "the agent keeps repeating the same move".
"""

OLD_UNSTICK = "UNSTICK_AFTER = 6        # frozen replies before scripted probes are interleaved"
NEW_UNSTICK = "UNSTICK_AFTER = 4        # frozen replies before scripted probes are interleaved (hpa: was 6)"

ADD_ACT = """
- Watch the HUD (score, lives, timer, level, money) in the screenshot. While it rises, keep the same plan but push harder; if it stops rising or a life was just lost, change what you are doing instead of repeating the last command.
"""

SELFTEST = [NEW_UNSTICK, "Watch the HUD (score, lives, timer, level, money)"]
FORBID = [OLD_UNSTICK]


def apply(cells, kinds):
    hits = 0
    for i, src in list(cells.items()):
        if OLD_UNSTICK in src:
            cells[i] = src.replace(OLD_UNSTICK, NEW_UNSTICK)
            hits += 1
    assert hits == 1, f"UNSTICK_AFTER line found {hits} times"

    marker = "Reply with ONE line of commands and nothing else."
    hits = 0
    for i, src in list(cells.items()):
        if marker in src and "SYSTEM_ACT =" in src:
            cells[i] = src.replace(marker, ADD_ACT.strip() + "\n" + marker, 1)
            hits += 1
    assert hits == 1, f"SYSTEM_ACT marker found {hits} times"
    return cells
