"""One model call at a time: a step, a chain of steps, and a gate between two of them."""
import re
from collections import namedtuple

from agent.schema import DONE

Stage = namedtuple("Stage", "name prompt gate")      # prompt may use {start} and {previous}
Chain = namedtuple("Chain", "state text why texts")      # state: "done" or "stopped"


class StepFailed(Exception):
    """A reply that did not finish normally. Half an answer is not an answer."""


def ask_once(model, prompt, meter=None):
    """One user message, no tools, no history. With a meter: hold room, call, settle."""
    request = [{"role": "user", "content": prompt}]
    need = meter.hold(request) if meter else 0
    try:
        reply = model.complete(request, [])
    except Exception:
        if meter:
            meter.settle(need, None)         # the call failed: give the room back
        raise
    if meter:
        meter.settle(need, reply)
    if reply.stop_reason != DONE:
        raise StepFailed(f"the reply did not finish ({reply.stop_reason})")
    return reply.text


def no_new_numbers(text, start):
    """A gate: every number in text must already be in start. '' means fine."""
    known = set(re.findall(r"\d+", start))
    new = [number for number in re.findall(r"\d+", text) if number not in known]
    return f"{new[0]} is not in the ticket" if new else ""


def run_chain(stages, start, model, meter=None):
    """Each call works on the last answer. A gate that finds a problem stops the chain."""
    texts, previous = [], start
    for stage in stages:
        previous = ask_once(model, stage.prompt.format(start=start, previous=previous), meter)
        texts.append(previous)
        wrong = stage.gate(previous, start) if stage.gate else ""
        if wrong:
            return Chain("stopped", previous, f"{stage.name}: {wrong}", texts)
    return Chain("done", previous, "", texts)
