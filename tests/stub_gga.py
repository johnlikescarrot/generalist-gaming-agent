"""Minimal stand-ins for the competition harness, for offline tests only."""
from dataclasses import dataclass, field


@dataclass
class Action:
    tool: str
    params: dict = field(default_factory=dict)


@dataclass
class Observation:
    image: bytes = b""
    elapsed_s: float = 0.0
    info: dict = field(default_factory=dict)
    last_action: dict | None = None
    frames: list = field(default_factory=list)
    history: list = field(default_factory=list)


class Echo:
    """Stand-in for the model agent: counts calls and answers a harmless wait."""

    def __init__(self):
        self.calls = 0

    def step(self, obs, tools):
        self.calls += 1
        return Action("wait", {"duration_ms": 10})
