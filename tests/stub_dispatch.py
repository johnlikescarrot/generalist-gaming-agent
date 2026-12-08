"""Stub of solvers/dispatch.py: game_of() + Agent(fallback=...)."""


from stub_gga import Action


def game_of(obs):
    gid = obs.info.get("game_id")
    return gid if gid in {"off_line", "blarglike", "cavebots", "asteroid_capitalist"} else None


class Agent:
    def __init__(self, fallback=None):
        self.fallback = fallback
        self.calls = 0
        self.last_elapsed = float("inf")

    def step(self, obs, tools):
        new_game = obs.elapsed_s < self.last_elapsed
        self.last_elapsed = obs.elapsed_s
        if game_of(obs) is None:
            self.calls += 1
            return self.fallback.step(obs, tools)
        return Action("skip", {})
