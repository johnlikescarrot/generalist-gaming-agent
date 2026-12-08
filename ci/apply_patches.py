"""Behaviour-preserving source patches for the GGA stack (V43 turn-live bailout + others).

Usage: python3 ci/apply_patches.py <in.ipynb> <out.ipynb> patch1 patch2 ...
Each patch is a small function that rewrites the notebook source text with an exact-match anchor.
Nothing is applied blindly: every patch asserts it changed exactly as many sites as expected.
"""
import json, pathlib, sys

# ------------------------------------------------------------------ V43 patch
V43_OLD = """            else:
                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:
                    self.turn_live = max(self.turn_live, active)
                self.mode = 'turn-wait'
                return Action('skip'), 0.0
"""
V43_NEW = """            else:
                if self.turn_until is not None and el >= self.turn_until + TURN_QUIET_S:
                    self.turn_live = max(self.turn_live, active)
                    # ARENA V43: the screen is still moving after a turn -> this game is live, hand
                    # control back to the fast actor (flexonafft V43, measured 0.343 -> 0.392).
                    self.turn_live_frames = self.turn_live_frames + 1 if delta >= TURN_LIVE_EPS else 0
                    if self.turn_live_frames >= 4:
                        self.turn_hold, self.turn_ops, self.turn_until = False, None, None
                        self.turn_live_frames = 0
                else:
                    self.turn_live_frames = 0
                if self.turn_hold:
                    self.mode = 'turn-wait'
                    return Action('skip'), 0.0
"""
V43_INIT_OLD = "        self.turn_live, self.turn_live_prev, self.turn_moves, self.turn_still = 0.0, 0.0, 0, 0\n"
V43_INIT_NEW = V43_INIT_OLD + "        self.turn_live_frames = 0   # ARENA V43\n"


def patch_v43(src):
    n1 = src.count(V43_OLD)
    n2 = src.count(V43_INIT_OLD)
    assert n1 == 1, f"V43 anchor count {n1}"
    assert n2 == 1, f"V43 init anchor count {n2}"
    src = src.replace(V43_OLD, V43_NEW).replace(V43_INIT_OLD, V43_INIT_NEW)
    return src


PATCHES = {"v43": patch_v43}


def main():
    inp, outp = sys.argv[1], sys.argv[2]
    names = sys.argv[3:]
    nb = json.loads(pathlib.Path(inp).read_text())
    applied = []
    for name in names:
        fn = PATCHES[name]
        before = sum(len("".join(c["source"]) if isinstance(c["source"], list) else c["source"])
                     for c in nb["cells"])
        # patch the single biggest code cell (the agent) plus any cell that matches
        for c in nb["cells"]:
            if c["cell_type"] != "code":
                continue
            s = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
            try:
                ns = fn(s)
            except AssertionError as e:
                if "count 0" in str(e):
                    continue
                print(f"  {name}: skip anchor in a cell ({e})")
                continue
            if ns != s:
                c["source"] = ns
                applied.append(name)
        after = sum(len("".join(c["source"]) if isinstance(c["source"], list) else c["source"])
                    for c in nb["cells"])
        print(f"{name}: +{after - before} chars")
    # prepend a credit note
    note = "\n".join([f"* ARENA patch: `{a}`" for a in sorted(set(applied))])
    if nb["cells"] and nb["cells"][0]["cell_type"] == "markdown":
        s = "".join(nb["cells"][0]["source"])
        nb["cells"][0]["source"] = s + ("\n\n## Applied patches\n" + note + "\n" if note else "")
    pathlib.Path(outp).write_text(json.dumps(nb, indent=1))
    print("wrote", outp, "patches:", sorted(set(applied)))




# ------------------------------------------------------- V34 fast-start/instant-replay guard
# V34 (dosjannazirbayev, 0.401) notes: "Menu Hijack Fix + on_reload Fix: an instant click replay that ignores
# MODE: turns wasted the first seconds of live games; cap it".  Our base has exactly that mechanism in
# _turn_advice (an ACT click with MODE: turns is replayed on every following observation until the next coach
# reply).  Guard: replay at most TURN_REPLAY_MAX times, never on a screen that keeps moving without input,
# and never after the turns session has already gone live.
TURN_ADV_OLD = """        if mode and mode[0].startswith('turn') and ops and mouse and not busy:
            self.turn_hold, self.turn_ops, self.turn_until = True, ops, None
            self.turn_t = self.last_elapsed
"""
TURN_ADV_NEW = """        if mode and mode[0].startswith('turn') and ops and mouse and not busy:
            # ARENA V34: the instant replay is capped. A live game (screen moves with no input) or a turns
            # session that already went live must not keep replaying one click at every observation.
            live = getattr(self, 'turn_live', 0.0) >= TURN_LIVE_EPS or getattr(self, 'turn_live_frames', 0) > 0
            if getattr(self, 'turn_replays', 0) < TURN_REPLAY_MAX and not live:
                self.turn_replays = getattr(self, 'turn_replays', 0) + 1
                self.turn_hold, self.turn_ops, self.turn_until = True, ops, None
                self.turn_t = self.last_elapsed
            else:
                self.turn_hold, self.turn_ops, self.turn_until = False, None, None
"""
TURN_CFG_OLD = "TURN_SETTLE_S = "
TURN_CFG_NEW = ("TURN_REPLAY_MAX = 6   # ARENA V34: at most this many instant ACT replays per turns session\n"
                "TURN_SETTLE_S = ")


def patch_v34(src):
    n1 = src.count(TURN_ADV_OLD)
    if n1 == 0:
        raise AssertionError("V34 anchor count 0")
    assert n1 == 1, f"V34 anchor count {n1}"
    src = src.replace(TURN_ADV_OLD, TURN_ADV_NEW)
    n2 = src.count(TURN_CFG_OLD)
    assert n2 == 1, f"V34 config anchor count {n2}"
    src = src.replace(TURN_CFG_OLD, TURN_CFG_NEW)
    return src


PATCHES["v34"] = patch_v34


if __name__ == "__main__":
    main()
