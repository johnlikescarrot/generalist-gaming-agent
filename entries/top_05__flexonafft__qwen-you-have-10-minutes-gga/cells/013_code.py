%%writefile /kaggle/working/o1/o1_pickers.py
"""Pickers: the fast tier. pick(options, context) returns the index of one option, every step.

context is a dict: jpeg (the current frame), scene (its o1_perception.Scene), description, controls,
goal (None when no orchestrator runs), notes (text the orchestrator read on the screens), previous (the
label played last step), static_steps (steps in a row the screen did not change), targets (colour ->
follow | take | avoid, from the orchestrator), player (its colour or None), player_at ((x, y) or None).

    RandomPicker   uniform over the list
    RulePicker     a code rule: play the orchestrator's first option, move down the list when the screen stalls
    ColourRulePicker  a code rule on the orchestrator's colour targets and the blob positions: no model per step
    DrexPicker     Drex Max: one forward pass gives every option a probability
"""
import io
import random
import time

from PIL import Image

from o1_perception import PLAYER_HOLE


DREX_IMAGE_SIDE = 448


STARTER_IMAGE_SIDE = 768
RULE_STALL_STEPS = 10
RULE_HOLD_STEPS = 5
AVOID_RADIUS = 0.12
TAKE_RADIUS = 0.15

STARTER_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress in the game. '
    'hold X holds key X until your next choice, and choosing it again presses it again. '
    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')
LIST_INSTRUCTIONS = (
    'You are playing the video game in the image. Choose the input that best makes progress toward the goal '
    'right now. hold keeps keys down until another key option is chosen. tap presses a key once. '
    'aim moves the mouse pointer, fire holds the left mouse button with the pointer there, click clicks once. '
    'toward and away move with the direction keys relative to the nearest thing of that colour. '
    'A key option leaves the mouse as it is and a mouse option leaves the keys as they are. '
    'wait lets go of every key and button.')


class RandomPicker:
    def __init__(self, seed=0):
        self.seed = seed
        self.rng = random.Random(seed)

    def new_game(self):
        self.rng = random.Random(self.seed)

    def pick(self, options, context):
        return self.rng.randrange(len(options))


class RulePicker:
    """No model. The orchestrator orders its list (start or restart input first), so the first
    option is its best guess; when the screen has not changed for RULE_STALL_STEPS the rule tries the next."""

    def __init__(self):
        self.new_game()

    def new_game(self):
        self.index, self.held, self.labels = 0, 0, None

    def pick(self, options, context):
        labels = [option.label for option in options]
        if labels != self.labels:
            self.labels, self.index, self.held = labels, 0, 0
        self.held += 1
        if context["static_steps"] >= RULE_STALL_STEPS and self.held >= RULE_HOLD_STEPS:
            self.index, self.held = (self.index + 1) % len(options), 0
        return self.index


class ColourRulePicker:
    """The orchestrator reads what each colour means once; this rule turns that into a move every step.

    Order: move away from an "avoid" colour that is close; else go to a "take" colour that is close;
    else move toward the "follow" colour; else toward any "take" colour on screen. With no colour
    target known or on screen it falls back to RulePicker.
    """

    def __init__(self):
        self.fallback = RulePicker()

    def new_game(self):
        self.fallback.new_game()

    def pick(self, options, context):
        index = {option.label: i for i, option in enumerate(options)}
        scene, origin = context["scene"], context["player_at"] or (0.5, 0.5)
        found = {}
        for colour, role in context["targets"].items():
            label = f"{'away' if role == 'avoid' else 'toward'} {colour}"
            near = scene.nearest(colour, origin, PLAYER_HOLE if colour == context["player"] else 0.0)
            if near is not None and label in index:
                found.setdefault(role, []).append((near[0], index[label]))
        close_avoid = [hit for hit in found.get("avoid", []) if hit[0] < AVOID_RADIUS]
        if close_avoid:
            return min(close_avoid)[1]
        close_take = [hit for hit in found.get("take", []) if hit[0] < TAKE_RADIUS]
        if close_take:
            return min(close_take)[1]
        if found.get("follow"):
            return min(found["follow"])[1]
        if found.get("take"):
            return min(found["take"])[1]
        return self.fallback.pick(options, context)


class DrexPicker:
    """`model` is a drex_max.model.DecisionModel, or anything with its predict(rows) method.

    With goal None, STARTER_INSTRUCTIONS and STARTER_IMAGE_SIDE the request is the host starter's request,
    word for word. Every token costs time (about 3 ms per option), so the request carries the option
    labels only: no per-option notes and no screen text beyond the one-line goal.
    """

    def __init__(self, model, instructions=LIST_INSTRUCTIONS, image_side=DREX_IMAGE_SIDE):
        self.model, self.instructions, self.image_side = model, instructions, image_side
        self.probability, self.thought_s = 0.0, 0.0

    def new_game(self):
        pass

    def pick(self, options, context):
        start = time.time()
        frame = Image.open(io.BytesIO(context["jpeg"])).convert("RGB")
        frame.thumbnail((self.image_side, self.image_side))
        state = f"Brief: {context['description']}\nControls: {context['controls']}\n"
        if context["goal"]:
            state += f"Goal now: {context['goal']}\n"
        state += f"Previous action: {context['previous']}"
        question = {"type": "choice", "instructions": self.instructions,
                    "criteria": {option.label: None for option in options}}
        probabilities = self.model.predict([{"state": state, "question": question, "images": [frame]}])[0]
        if len(probabilities) != len(options):
            raise ValueError(f"{len(probabilities)} probabilities for {len(options)} options")
        best = max(range(len(options)), key=probabilities.__getitem__)
        self.probability, self.thought_s = probabilities[best], time.time() - start
        return best
