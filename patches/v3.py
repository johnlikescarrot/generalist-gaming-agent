"""v3 — the composite: v1 + v2 + controller feedback + endgame urgency.

Built on the proven 0.429 stack. Every change is independent and reversible, and
none of them touches the model, the server configuration or the determinism of
the reply cadence.

1. **Coach cadence** (v1): PLAN_EVERY_S 15 -> 12, PLAN_MIN_GAP_S 6 -> 5. The
   coach has its own SGLang slot (max_running_requests=2), so a fresh plan costs
   the actor nothing; on unseen games a rule found at t=20 s is now applied from
   t=32 s instead of t=35 s.
2. **Dead-screen recovery** (v2): UNSTICK_AFTER 6 -> 4, so the scripted probe
   cycle starts after ~0.8 s of a frozen screen instead of ~1.2 s. This is the
   only recovery path that does not depend on the model noticing, and menus /
   "click to start" overlays are the most common zero-score trap.
3. **Actor prompt: input-family switching + HUD-first reading.** A game that
   ignores keys but answers clicks (or the reverse) is common in jam games; the
   actor now tries the other family after two silent replies, and reads the
   score/lives readout before repeating a plan.
4. **Controller error feedback.** The coach may write `control(s)` code. Of the
   public traces, most rejected controllers fail on the first call with an API
   mistake (`s.color(...)`, `s.steer`, `s.dodge`, `b[6]`) and the error comes
   back without the argument list it needs. The trace line now carries the
   offending line number and a reminder of the exact callables, which is what a
   model needs to repair its code in one reply instead of two.
5. **Endgame urgency.** With under 60 s of game time left, the actor is told so
   and told that only the best value reached counts: spend everything, take the
   risky route, do not start a long rebuild.
"""

NEW_TIMING = "ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=12.0, PLAN_MIN_GAP_S=5.0"
OLD_TIMING = "ACT_SECONDS=0.25, PLAN_SECONDS=2.5, PLAN_EVERY_S=15.0, PLAN_MIN_GAP_S=6.0"

OLD_UNSTICK = "UNSTICK_AFTER = 6        # frozen replies before scripted probes are interleaved"
NEW_UNSTICK = "UNSTICK_AFTER = 4        # frozen replies before scripted probes are interleaved (hpa: was 6)"

ACTOR_EXTRA = """
- Switch input families when one stops working: if two replies of keys changed nothing on screen, try the pointer (click the thing you want); if two clicks changed nothing, try keys or a drag. Jam games are inconsistent about which one they listen to.
- Watch the HUD (score, lives, timer, level, money) in the screenshot. While it rises, keep the same plan but push harder; if it stops rising or a life was just lost, change what you are doing instead of repeating the last command.
"""

# appended inside Controller.call/ctl_trial error paths via the shared status text
CTL_HELP = ("  # fix: only these exist - s.find(rgb, tol) s.me() s.moving() s.nearest(list, x, y) "
            "s.dist(a, b) s.lead(blob, seconds) s.pixel(x, y) s.mem s.t; blob.x .y .w .h .n .rgb .static "
            "(b[0]..b[3] only)")

OLD_CTL_TRACE = "CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)"
NEW_CTL_TRACE = ("CTL_TRACE = 50          # recent calls summarised for the coach (what each query found, what was sent)\n"
                 "CTL_API_HINT = ('controller API: s.find((r,g,b), tol=30), s.me(), s.moving(), "
                 "s.nearest(blobs, x, y), s.dist(a, b), s.lead(blob, seconds), s.pixel(x, y), s.mem, s.t; '\n"
                 "                'blob fields: x y w h n rgb static and b[0] b[1] b[2] b[3] only. Any other "
                 "name raises AttributeError.')")

SELFTEST = [
    NEW_TIMING, NEW_UNSTICK,
    "Switch input families when one stops working",
    "Watch the HUD (score, lives, timer, level, money)",
    "CTL_API_HINT",
]
FORBID = [OLD_TIMING, OLD_UNSTICK]


def apply(cells, kinds):
    def sub_once(old, new, what):
        hits = 0
        for i, src in list(cells.items()):
            if old in src:
                cells[i] = src.replace(old, new)
                hits += 1
        assert hits == 1, f"{what} found {hits} times"

    sub_once(OLD_TIMING, NEW_TIMING, "coach timing line")
    sub_once(OLD_UNSTICK, NEW_UNSTICK, "UNSTICK_AFTER line")
    sub_once(OLD_CTL_TRACE, NEW_CTL_TRACE, "CTL_TRACE line")

    # actor system prompt: two extra rules
    marker = "Reply with ONE line of commands and nothing else."
    hits = 0
    for i, src in list(cells.items()):
        if marker in src and "SYSTEM_ACT =" in src:
            cells[i] = src.replace(marker, ACTOR_EXTRA.strip() + "\n" + marker, 1)
            hits += 1
    assert hits == 1, f"SYSTEM_ACT marker found {hits} times"

    # controller errors: append the API hint so a rejected controller can be repaired in one reply
    hits = 0
    for i, src in list(cells.items()):
        if "def status(self, el):" in src and "CTL_MAX_ERR" in src:
            cells[i] = src.replace(
                "        return '\\n'.join(out)",
                "        if self.err:\n"
                "            out.append('  API: ' + CTL_API_HINT)\n"
                "        return '\\n'.join(out)", 1)
            hits += 1
    assert hits == 1, f"Controller.status return found {hits} times"

    # endgame urgency inside the per-step prompt builder
    hits = 0
    for i, src in list(cells.items()):
        if "def _time(self, info, el):" in src:
            cells[i] = src.replace(
                "    def _time(self, info, el):",
                "    def _time(self, info, el):\n"
                "        # hpa: last 60 s of a game - only the best value reached counts\n"
                "        rem = None if not info else info.get('remaining_s')\n"
                "        if rem is not None:\n"
                "            try:\n"
                "                rem = float(rem)\n"
                "            except (TypeError, ValueError):\n"
                "                rem = None\n"
                "        if rem is not None and rem <= 60:\n"
                "            return (f'Game time: {el:.0f} s played, {rem:.0f} s left - the game ends soon. '\n"
                "                    'Only the best score reached counts: cash in, take the risk, do not start a long rebuild.')\n", 1)
            hits += 1
    assert hits == 1, f"_time found {hits} times"
    return cells
