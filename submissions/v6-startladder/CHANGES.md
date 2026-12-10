# v6-startladder

Base: `dosjannazirbayev/notebook47bfca4f36` (public 0.401) — the richest of the top-10 public
lineages: the ozertuu 0.429 actor/coach stack plus the "v34" feature set (fast motion mask,
hue-safe colour masks, velocity lead, native drag contract, strict numeric score parser with peak
memory, failure reflections, period-2/3 cycle detection, anim-safe tap spacing, turn-mode v3).

Why this base rather than the 0.429 title-holder: the v34 toggles are the only set of public changes
written for *unseen genres* (the private half is 28 unseen games), and its public score sits inside
the 0.001-0.03 run-to-run band of the 0.429 notebook.

## The change

Public LB arithmetic from the published CPU-only entry (`dariushafshar/gga-cpu-only-0-196-public-lb-
sample-games-alone`): solving only the four sample games yields 0.196, i.e. ~0.78 on those four and
~0 on the other twelve public games. Our 0.403 therefore means the twelve unseen public games score
~0.28, while the 0.588 leader scores ~0.52 on them. The gap is unseen-game play, and the cheapest
large loss in that set is an episode that never starts: nothing is pressed, the score stays 0 for ten
minutes.

`start_candidates()` in the upstream stack already builds the right press list from each game's own
`controls` text — but it only runs when the harness' menu detector fires (`on_menu`). A start screen
the detector does not recognise is never pressed. Three additive hunks:

| # | Where | Change |
|---|---|---|
| H1 | wrapper cell (`Agent.step`) | **blind start ladder**: while the opening screen is static (`static_steps >= 5`), no controller runs and no turns hold is active, press the next brief-derived start candidate every 1.4 s of game time, up to 10 presses, inside the first 30 s. Stops for good once the screen reacts to a press. |
| H2 | v34 cell (`_decide_action`) | the scripted-unstick gate also opens during the first 25 s of a frozen episode, not only when the coach has called the screen a menu or after 60 frozen replies. |
| H3 | v34 cell (`UNSTICK`) | keys are interleaved with the clicks so a "press any key" screen is answered immediately; four extra movement/key probes. |

All three are guarded so they cannot fire during sample-game solvers (they live in the model agent),
during a coach-written controller, or during a turns hold. Prompts, model server, coach cadence,
controller, crop, the four sample-game solvers and the serve cell are byte-identical to the base.

## Verification

* 22/22 code cells parse (`ast.parse` after stripping magics);
* the diff against the base touches exactly two code cells (v34: +16/-2 and +43/-1 lines) and the
  title markdown;
* no new dependency, no extra startup work, GPU/internet flags unchanged.
