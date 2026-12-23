"""Hand-off: the whole conversation moves to another agent, and the first one stops."""
from agent.control.control import Control
from agent.control.stop import Stop
from agent.loop import run_agent
from agent.memory.resume import Resume
from agent.tools.precise import form
from agent.tools.registry import Tool


class Desk(Control):
    """Level 6's Control, plus one rule: a transfer_to_... call ends this agent's run."""

    def after_tools(self, step, calls, results):
        names = [call["name"] for call in calls if call["name"].startswith("transfer_to_")]
        if names:
            return Stop("handed_over", names[0])       # its own reason, not a step limit
        return super().after_tools(step, calls, results)


def transfer_tool(name, note):
    """A tool that does nothing but say 'handed over': the Desk does the real work."""
    return Tool("transfer_to_" + name, note, form({}, []), lambda: "handed over")


def take_over(first, model, registry, window):
    """The next agent starts from the first one's whole history (Level 5's Resume)."""
    resume = Resume(first.conv.messages, first.steps, [])
    return run_agent("", model, registry, window=window, resume=resume)
