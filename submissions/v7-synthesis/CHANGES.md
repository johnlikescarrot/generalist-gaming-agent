# GGA v7 synthesis — controller surface + guarded top-10 guards (target > 0.588)

Built by `scripts/build_v7.py` as the composition of the two strongest verified
candidates on the 0.429 public backbone:

1. **`submissions/synth-v1`** — `ozertuu/gga-sglang-cache-builder` (public 0.429)
   plus the dependency-closed `CtlState` surface from
   `dosjannazirbayev/notebook47bfca4f36` (v34, 0.401): `s.lead`, `s.color`,
   `s.vel`, `s.steer`, `s.dodge`, `s.rot_steer`, `s.box`, `s.row_x`, `s.grid`,
   `s.bfs`, `ctl_color_mask`, the strict score parser. The 0.429 base's coach
   prompt *advertises* these calls but the base does not define them, so every
   use raised AttributeError, the controller was rejected, and the game fell
   back to the blind actor loop — the dominant failure mode on unseen games.
   The entry-08 base also already ships the turn-live handoff (four live frames
   release a turns hold, flexonafft 0.343 -> 0.392).
2. **`submissions/v5-synthesis`** — the guarded top-10 change set on the same
   backbone: `REFLECT` failure lessons, robust coach-field parsing, stall
   recovery with freshness guards, stall frame pair, controller quiet timeout
   15 s, controller auto-resume after transient scene changes, conservative
   turn settle, v3-unstick frozen-screen throttle, score-stagnation advice,
   endgame urgency, period-2 cycle warning, strict numeric SCORE parsing.

Merge rules (enforced by the builder):

* every v5 hunk is an exact-match anchor against the synth agent cell and must
  match exactly once, or the build aborts;
* v5's turn-live hunk is skipped **only** because entry-08 already contains the
  handoff (asserted: `turn_live_frames` present);
* no synth insertion is removed or rewritten — the donor surface stays intact;
* every code cell must `ast.parse` after the merge.

Credits: ozertuu, kindasomethin, shoryakumarmishra, dosjannazirbayev,
flexonafft, goodpjw2008, areebbb, dennis6886, lopure, zhitaozou, dfranzen,
pennyroyal, and the other top-10 authors.

## Builder report

* applied hunks: 26
* skipped hunks: 1
  * replace base[1724:1726] (redundant: entry-08 turn-live)
* agent cell: 112014 -> 138372 chars
* all code cells parse (`ast.parse`)
