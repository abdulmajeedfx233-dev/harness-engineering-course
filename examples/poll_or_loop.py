"""Waiting is not looping. A real six-second job, asked about again and again."""
import time

from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel, answer, ask
from agent.tools.precise import box, form
from agent.tools.registry import Registry, Tool

JOB_SECONDS, POLL_SECONDS = 6.0, 0.5       # six seconds, so a busy PC cannot finish it before the guard speaks


class Job:
    """A build that finishes by itself, JOB_SECONDS after it was started."""

    def __init__(self):
        self.began = time.monotonic()

    def status(self):
        time.sleep(POLL_SECONDS)                          # asking takes a moment
        return "build: finished, ok" if time.monotonic() - self.began >= JOB_SECONDS else "build: still running"

    def wait(self):
        time.sleep(max(0, JOB_SECONDS - (time.monotonic() - self.began)))
        return "build: finished, ok"


def run(title, tool_name, waits, replies):
    job = Job()
    registry = Registry()
    note = "Ask how the build is going."
    registry.add(Tool("job_status", note, form({}, []), job.status, waits=waits))
    registry.add(Tool("wait_for_job", "Wait here until the build ends, then say how it ended.", form({}, []),
                      job.wait))
    control = Control(guard=Guard([], [t.name for t in registry.tools.values() if t.waits]), say=lambda line: None)
    lines = []
    began = time.monotonic()
    result = run_agent("watch the build", ScriptedToolModel(replies), registry, max_steps=len(replies), control=control,
                       report=lambda step, call, res: lines.append(f"  step {step}  {call['name']} -> {res['content']}"))
    print(f"== {title}")
    print("\n".join(lines[:3]) + (f"\n  ... {len(lines) - 4} more\n" + lines[-1] if len(lines) > 4 else ""))
    print(f"-> {result.stop} after {result.steps} steps, {time.monotonic() - began:.1f} seconds"
          + (f" ({result.text})" if result.stop != "done" else "") + "\n")


polls = [ask(f"call_{n}", "job_status", {}) for n in range(1, 15)] + [answer("The build finished.")]
run("asked again and again; the guard does not know it is waiting", "job_status", False, polls)
run("the same polls, the tool marked waits=True", "job_status", True, polls)
run("waiting inside the tool: one step, one answer", "wait_for_job", False,
    [ask("call_1", "wait_for_job", {}), answer("The build finished.")])
