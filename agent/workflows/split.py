"""Orchestrator-workers: one call names the pieces, others do them, one call joins them."""
from collections import namedtuple

from agent.tools.precise import box
from agent.workflows.parallel import run_all
from agent.workflows.structured import Shape, ask_for

Split = namedtuple("Split", "pieces done text")


def split_and_run(model, prompt, allowed, work, join, most=4, meter=None):
    """The model names the pieces once. We keep allowed names, at most `most`, and run them."""
    shape = Shape({"pieces": box("The names of the pieces, from this list: "
                                + ", ".join(allowed), "array")})
    answer = ask_for(model, prompt, shape, meter=meter)
    named = answer.data["pieces"] if answer.ok else []
    pieces = [name for name in dict.fromkeys(named) if name in allowed][:most]
    done = run_all([lambda name=name: work(name) for name in pieces], workers=most)
    return Split(pieces, done, join([d.value for d in done]) if pieces else "")
