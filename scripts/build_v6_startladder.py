#!/usr/bin/env python3
"""Build our candidate notebook from the strongest public lineage (entry 04, v34 toggles).

Additive, diff-verifiable changes, all aimed at the failure mode that costs whole episodes:
a game whose start screen the harness' menu detector does not recognise, so nothing is
ever pressed and the episode scores 0.

  H1  wrapper cell: a deterministic "blind start ladder" -- while the opening screen is
      static and no controller / turns hold is running, sweep the start candidates built
      from the brief's own controls text (keys first, then a click sweep). It stops for
      good once the screen reacts to a press, or after LADDER_TRIES presses.
  H2  v34 cell: the scripted-unstick gate also opens during the first OPENING_UNSTICK_S
      seconds of a frozen episode, so a game that waits for a key is not left idle while
      the coach has not yet called the screen a menu.
  H3  v34 cell: keys are interleaved into the unstick probe list.

Everything else (prompts, model server, coach cadence, controller, crop, the four
sample-game solvers, the serve cell) is byte-identical to the source notebook.
"""
import json
import sys
from pathlib import Path

SRC = Path("top10/04_dosjannazirbayev_notebook47bfca4f36/notebook47bfca4f36.ipynb")
OUT_DIR = Path("submissions/v6-startladder")
OUT_NB = OUT_DIR / "gga-v6-startladder.ipynb"

H3_ANCHOR = """UNSTICK = [
    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',
    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',
]"""

H3_CODE = """UNSTICK = [
    'click 500 500', 'tap Enter', 'tap Space', 'click 500 620', 'click 500 760', 'tap ArrowDown; tap Enter',
    'click 500 380', 'hold ArrowRight 600; tap ArrowUp', 'click 500 880', 'click 320 500',
    # additive (v6): keys before clicks, so a "press any key" screen is answered at once
    'tap Enter', 'tap ArrowUp', 'hold ArrowLeft 600', 'hold ArrowUp 600', 'tap Space',
]"""

KNOBS_ANCHOR = "from concurrent.futures import ThreadPoolExecutor"

KNOBS_CODE = """# ---- v6 knobs (additive) ------------------------------------------------------------------------
LADDER_ON = True              # blind start ladder (runs in the wrapper cell)
LADDER_WINDOW_S = 30.0        # game seconds after the episode starts in which ladder presses may fire
LADDER_STATIC_STEPS = 5       # consecutive unchanged observations (~1 s) before the first press
LADDER_EVERY_S = 1.4          # game seconds between ladder presses
LADDER_TRIES = 10             # presses before the ladder gives up for this episode
OPENING_UNSTICK_S = 25.0      # the v34 unstick probe list may also fire this early on a frozen screen

from concurrent.futures import ThreadPoolExecutor"""

H2_ANCHOR = """        # 5. Scripted unstick probes (gated to menu / long freeze) or Fast Actor (with stall-only 2-frame)
        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0
                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):"""

H2_CODE = """        # 5. Scripted unstick probes (gated to menu / long freeze / the static opening) or Fast Actor
        #    The opening clause is additive (v6): a game that waits for a key the coach has not described
        #    yet must not be left idle for the first half minute of its episode.
        opening_stall = OPENING_UNSTICK_S > 0 and el <= OPENING_UNSTICK_S and self.frozen >= UNSTICK_AFTER + 4
        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0
                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0)
                     or opening_stall)):"""

W_IMPORT_ANCHOR = "from o1_actions import InputState, starter_options"
W_IMPORT = """from o1_actions import InputState, starter_options, parse_option

# v6: extra blind-ladder presses beyond the brief-derived start candidates
LADDER_EXTRA = [o for o in (parse_option(s) for s in (
    'tap Space', 'tap Enter', 'click 50% 50%', 'click 50% 78%', 'tap ArrowUp',
    'click 50% 62%', 'tap ArrowRight', 'tap ArrowLeft', 'click 50% 90%')) if o is not None]"""

W_INIT_ANCHOR = """    def _new_game(self, info):
        super()._new_game(info)
        self.menu_tries_here = 0"""

W_INIT = """    def _new_game(self, info):
        super()._new_game(info)
        self.menu_tries_here = 0
        # v6: blind start ladder state, reset for every episode
        self.ladder_done = False
        self.ladder_i = 0
        self.ladder_tries = 0
        self.ladder_last_el = None
        self.ladder_pool = []"""

W_LADDER_ANCHOR = """        if can_probe:
            option = self._start_candidate(obs)"""

W_LADDER = """        # ---- BLIND START LADDER (v6, additive) ------------------------------------------------------
        # The harness' menu detector needs a recognisable menu. When the opening screen is static and
        # nothing has happened, sweep the start candidates the brief's own controls text names, so a
        # game whose start screen is not recognised still gets pressed. It stops for good once the
        # screen reacts to a press, or after LADDER_TRIES presses, and never runs during a controller
        # or a turns hold.
        if (LADDER_ON and not can_probe and not getattr(self, 'ladder_done', False)
                and not (ctl is not None and ctl.on) and not getattr(self.gemma, 'turn_hold', False)
                and obs.elapsed_s <= LADDER_WINDOW_S):
            if self.static_steps < LADDER_STATIC_STEPS:
                if getattr(self, 'ladder_tries', 0) > 0:
                    self.ladder_done = True          # the screen reacted: something started
                    print('ladder stopped at %.1fs after %d presses' % (obs.elapsed_s, self.ladder_tries),
                          flush=True)
            elif self.ladder_last_el is None or obs.elapsed_s - self.ladder_last_el >= LADDER_EVERY_S:
                if getattr(self, 'ladder_tries', 0) >= LADDER_TRIES:
                    self.ladder_done = True
                else:
                    if not self.ladder_pool:
                        self.ladder_pool = [o for o in (list(self.candidates) + LADDER_EXTRA) if o is not None]
                    option = self.ladder_pool[self.ladder_i % len(self.ladder_pool)]
                    self.ladder_i += 1
                    self.ladder_tries = getattr(self, 'ladder_tries', 0) + 1
                    self.ladder_last_el = obs.elapsed_s
                    print('ladder press %d at %.1fs: %s' % (self.ladder_tries, obs.elapsed_s, option.label),
                          flush=True)
                    self.previous = option.label
                    self.step_s = time.time() - began
                    w = int((obs.info or {}).get('width') or 640)
                    h = int((obs.info or {}).get('height') or 640)
                    return self.inputs.play(option, w, h, scene, self.world)
        if can_probe:
            option = self._start_candidate(obs)"""

CHANGES = ["H1 blind start ladder (wrapper cell)", "H2 opening unstick window (v34 cell)",
           "H3 keys in the unstick probe list (v34 cell)"]


def patch(src, anchor, new, label):
    n = src.count(anchor)
    if n != 1:
        raise SystemExit("%s: anchor matched %d times (need 1)" % (label, n))
    return src.replace(anchor, new)


def main():
    nb = json.loads(SRC.read_text())
    idx = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    c_v34, c_wrap = idx[3], idx[9]

    v34 = "".join(nb["cells"][c_v34]["source"])
    wrap = "".join(nb["cells"][c_wrap]["source"])

    v34 = patch(v34, H3_ANCHOR, H3_CODE, "H3")
    v34 = patch(v34, KNOBS_ANCHOR, KNOBS_CODE, "knobs")
    v34 = patch(v34, H2_ANCHOR, H2_CODE, "H2")

    wrap = patch(wrap, W_IMPORT_ANCHOR, W_IMPORT, "import")
    wrap = patch(wrap, W_INIT_ANCHOR, W_INIT, "init")
    wrap = patch(wrap, W_LADDER_ANCHOR, W_LADDER, "ladder")

    nb["cells"][c_v34]["source"] = v34.splitlines(keepends=True)
    nb["cells"][c_wrap]["source"] = wrap.splitlines(keepends=True)

    md = "".join(nb["cells"][0]["source"])
    nb["cells"][0]["source"] = (md + "\n\n---\n**v6-startladder**: entry-04 v34 lineage plus a blind start "
                                "ladder and an opening unstick window (see CHANGES.md).\n").splitlines(keepends=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_NB.write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    print("wrote %s (%d bytes), %d cells; hunks: %s"
          % (OUT_NB, OUT_NB.stat().st_size, len(nb["cells"]), ", ".join(CHANGES)))


if __name__ == "__main__":
    sys.exit(main())
