"""The agent loop: call the model, run the tools it asks for, repeat."""
import os
import sys

from agent.context.window import WindowFull
from agent.control.stop import Stop
from agent.messages import Conversation
from agent.model import ScriptExhausted
from agent.schema import CUT_OFF, DONE, assistant_message, tool_result


class RunResult:
    """How a run ended: why it stopped, the final text, the steps, the history."""

    def __init__(self, stop, text, steps, conv, report=None):
        self.stop = stop      # "done", "cut_off", "unexpected", "step_limit", "window_full", "error" or "ask_a_person"
        self.text = text      # the final answer, or the reason we stopped
        self.steps = steps    # how many model calls were made
        self.conv = conv      # the whole history, to read afterwards
        self.report = report  # Level 6: the stop report (None when control is off)


def run_agent(task, model, registry, system="", max_steps=10,
              approve=None, transcript=None, report=None, window=None,
              log=None, resume=None, after_step=None, crash_in_tool=None, meta=None, control=None):
    """Level 5 adds: log (a SessionLog), resume (a Resume), after_step (the checkpoint hook),
    crash_in_tool (a demo switch) and meta (extra facts for the log's start line).
    Level 6 adds control: one object with hooks that may add a harness message or end the run."""
    if window is not None:                       # Level 4: the window policy owns the system text
        system = window.system_text
    conv = Conversation(system=system)
    first = 1
    if resume:                                   # Level 5: the history comes from the log
        conv.messages = list(resume.messages)
        first = resume.steps + 1
    else:
        conv.add("user", task)
        if log:
            log.append("start", task=task, system=system, **(meta or {}))

    def finish(stop, text, steps):
        if log and stop != "ask_a_person":
            from agent.memory.session import fingerprint
            log.append("end", stop=stop, text=text, steps=steps, fingerprint=fingerprint(conv.messages))
        result = RunResult(stop, text, steps, conv)
        if control:                              # Level 6: every run ends with a report
            result.report = control.report(stop, text, steps, conv)
        return result

    def steer(move, steps):
        """A hook answered. Nothing: go on. Stop: end the run. Say: add a harness message."""
        if move is None:
            return None
        if isinstance(move, Stop):
            return finish(move.reason, move.text, steps)
        conv.add("user", move.text)              # after all the tool results of the step
        if log:
            log.append("harness_message", step=steps, text=move.text)
        return None

    def run_calls(step, calls):
        """calls: [(call, how)] with how "run", "already_done" or "ask". Returns False to stop."""
        for call, how in calls:
            if how == "ask":
                return False
            if how == "already_done":
                result = tool_result(call["id"], "already applied (checked on resume)")
            else:
                before = None
                if log:
                    def before(call=call):       # after approval, just before the tool runs
                        log.append("tool_start", step=step, call=call)
                registry.step = step
                result = registry.dispatch(call, approve, before_run=before)
                if crash_in_tool == step:        # a demo switch: die after the tool ran, before its result is logged
                    print(f"--crash-in-tool {step}: step {step}'s tool has run; ending the process now (exit code 3)")
                    sys.stdout.flush()
                    os._exit(3)
            conv.messages.append(result)         # the result goes into the history
            if log:
                log.append("tool_result", step=step, result=result)
            if transcript:
                transcript.log("tool_result", result)
            if report:
                report(step, call, result)
        return True

    if resume and resume.open_calls:             # the last reply's calls that never got a result
        if not run_calls(resume.steps, resume.open_calls):
            return finish("ask_a_person", resume.ask_text, resume.steps)
        if after_step:
            after_step(resume.steps, [c for c, _ in resume.open_calls])

    if control:                                  # Level 6: may the run start at all?
        end = steer(control.start(), 0)
        if end:
            return end

    for step in range(first, max_steps + 1):            # a hard cap, so it always ends
        if control:                              # H1: can we afford this step?
            end = steer(control.before_step(step, conv, registry.definitions()), step - 1)
            if end:
                return end
        if window:
            window.prepare(conv, registry.definitions())     # Level 4: clear or compact first
        request = conv.to_request()                  # the WHOLE history, every time
        if window:
            try:
                window.check(request, registry.definitions())   # Level 4: does it fit?
            except WindowFull as err:
                return finish("window_full", str(err), step)
        if transcript:
            transcript.log("request", {"step": step, "messages": request})
        try:
            reply = model.complete(request, registry.definitions())
        except ScriptExhausted as err:
            return finish("error", str(err), step)
        conv.messages.append(assistant_message(reply))   # keep the reply, calls and all
        if log:
            log.append("reply", step=step, text=reply.text, tool_calls=reply.tool_calls,
                       stop_reason=reply.stop_reason)
        if transcript:
            transcript.log("reply", {"step": step, "text": reply.text,
                                     "tool_calls": reply.tool_calls,
                                     "stop_reason": reply.stop_reason})
        if control:                              # H2: count the reply; a goodbye call ends here
            end = steer(control.after_reply(step, request, registry.definitions(), reply), step)
            if end:
                return end
        if reply.stop_reason == CUT_OFF:             # half a reply: run nothing
            return finish("cut_off", "the reply hit its length cap", step)
        if not reply.tool_calls:
            if reply.stop_reason == DONE:
                move = control.on_done(step, reply.text) if control else None
                if move is not None:             # H3: "done" was refused or turned into a stop
                    end = steer(move, step)
                    if end:
                        return end
                    continue
                return finish("done", reply.text, step)
            return finish("unexpected", "stop reason " + reply.stop_reason, step)
        run_calls(step, [(call, "run") for call in reply.tool_calls])   # one reply may ask for several
        if after_step:
            after_step(step, reply.tool_calls)
        if control:                              # H4: guard, plan and ask_person look at the step
            results = conv.messages[-len(reply.tool_calls):]
            end = steer(control.after_tools(step, reply.tool_calls, results), step)
            if end:
                return end
    return finish("step_limit", f"no final answer after {max_steps} steps", max_steps)
