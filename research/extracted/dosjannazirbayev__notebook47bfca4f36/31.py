from solvers.dispatch import Agent as Dispatch, game_of
from gga.protocol import Action as _Action

StartStepAgent = Agent

# Which games this submission plays (everything else gets skip = 0 points):
#   'all'          sample games -> scripted solvers, hidden games -> start step + model (normal entry)
#   'hidden_only'  hidden part alone: LB x 16/12 = mean per hidden game (= what carries to private)
#   'samples_only' sample solvers only (no model needed)
MODE = 'all'
assert MODE in ('all', 'hidden_only', 'samples_only'), MODE
print('MODE =', MODE)


class Agent(Dispatch):
    """Sample games -> scripted solver; every other game -> start step + MODEL_AGENT (filtered by MODE)."""
    def __init__(self):
        super().__init__(fallback=StartStepAgent())

    def step(self, obs, tools):
        sample = game_of(obs) is not None
        if (MODE == 'hidden_only' and sample) or (MODE == 'samples_only' and not sample):
            return _Action('skip', {})
        return super().step(obs, tools)
