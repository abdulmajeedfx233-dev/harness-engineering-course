"""One worker's view of the team's meter: its own steps, and everyone's tokens."""
import time

from agent.control.policy import Meter


class Slice(Meter):
    """Level 6's Meter for one worker. Its tokens also count on the team's SharedMeter."""

    def __init__(self, team, limits, clock=time.monotonic):
        super().__init__(limits, clock)
        self.team, self.need = team, 0       # need: the room this worker holds right now

    def gauges(self, step, request, definitions):
        rows = super().gauges(step, request, definitions)           # its own limits
        shared = self.team.gauges(step, request, definitions)
        return rows + [("team " + name, left, each) for name, left, each in shared
                       if name == "tokens"]

    def room(self, step, request, definitions):
        """Look and hold in one move, so two workers cannot take the same room."""
        with self.team.lock:
            verdict, name = super().room(step, request, definitions)
            if verdict == "go" or (verdict == "land" and step > 1):
                self.need = self.team.hold(request, definitions)
            return verdict, name

    def record(self, tokens_sent, reply):
        """A reply came: give back the hold, and add what was really used."""
        super().record(tokens_sent, reply)
        with self.team.lock:
            self.give_back()
            self.team.record(tokens_sent, reply)

    def give_back(self):
        """A worker that ends without a reply must not keep the room it held."""
        with self.team.lock:
            self.team.held -= self.need
            self.need = 0
