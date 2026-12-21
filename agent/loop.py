"""The agent loop: call the model, run the tools it asks for, repeat."""
from agent.context.window import WindowFull
from agent.messages import Conversation
from agent.model import ScriptExhausted
from agent.schema import CUT_OFF, DONE, assistant_message


class RunResult:
    """How a run ended: why it stopped, the final text, the steps, the history."""

    def __init__(self, stop, text, steps, conv):
        self.stop = stop      # "done", "cut_off", "unexpected", "step_limit", "window_full" or "error"
        self.text = text      # the final answer, or the reason we stopped
        self.steps = steps    # how many model calls were made
        self.conv = conv      # the whole history, to read afterwards


def run_agent(task, model, registry, system="", max_steps=10,
              approve=None, transcript=None, report=None, window=None):
    if window is not None:                       # Level 4: the window policy owns the system text
        system = window.system_text
    conv = Conversation(system=system)
    conv.add("user", task)
    for step in range(1, max_steps + 1):            # a hard cap, so it always ends
        if window:
            window.prepare(conv, registry.definitions())     # Level 4: clear or compact first
        request = conv.to_request()                  # the WHOLE history, every time
        if window:
            try:
                window.check(request, registry.definitions())   # Level 4: does it fit?
            except WindowFull as err:
                return RunResult("window_full", str(err), step, conv)
        if transcript:
            transcript.log("request", {"step": step, "messages": request})
        try:
            reply = model.complete(request, registry.definitions())
        except ScriptExhausted as err:
            return RunResult("error", str(err), step, conv)
        conv.messages.append(assistant_message(reply))   # keep the reply, calls and all
        if transcript:
            transcript.log("reply", {"step": step, "text": reply.text,
                                     "tool_calls": reply.tool_calls,
                                     "stop_reason": reply.stop_reason})
        if reply.stop_reason == CUT_OFF:             # half a reply: run nothing
            return RunResult("cut_off", "the reply hit its length cap", step, conv)
        if not reply.tool_calls:
            if reply.stop_reason == DONE:
                return RunResult("done", reply.text, step, conv)
            return RunResult("unexpected", "stop reason " + reply.stop_reason, step, conv)
        for call in reply.tool_calls:                # one reply may ask for several
            result = registry.dispatch(call, approve)
            conv.messages.append(result)             # the result goes into the history
            if transcript:
                transcript.log("tool_result", result)
            if report:
                report(step, call, result)
    return RunResult("step_limit", f"no final answer after {max_steps} steps",
                     max_steps, conv)
