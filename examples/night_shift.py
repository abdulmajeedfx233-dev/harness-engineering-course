"""The whole night with ONE meter: label, route, draft, test, and ONE job for an agent."""
import argparse
from collections import Counter, namedtuple

from agent.control.control import Control
from agent.control.loopguard import Guard
from agent.control.policy import Limits
from agent.control.verify import Verifier
from agent.demo_control import refund_model
from agent.demo_workflows import REFUND_STAGES, Counting, stand_in
from agent.loop import run_agent
from agent.memory import checkpoint, tasks
from agent.tools.precise import precise_tools
from agent.workflows.parallel import run_all
from agent.workflows.router import route
from agent.workflows.shared import SharedMeter
from agent.workflows.step import run_chain
from agent.workflows.structured import Answer
from agent.workflows.triage import LABELS, attach, triage
from examples._saved import tickets, scratch


JOB = "Work on the next failing feature."
Night = namedtuple("Night", "labels drafts stopped calls tests agent")


def night(texts, model, meter, tests, agent, say=print):
    """tests() -> text like '1 failed, 6 passed'. agent(meter) -> a RunResult."""
    names = list(texts)
    done = run_all([lambda n=n: triage(texts[n], model, meter) for n in names], workers=4)
    labels = {n: d.value if d.ok else "unsure" for n, d in zip(names, done)}
    asked = model.calls
    say(f"1 label     {len(names)} tickets, 4 at a time: {asked} calls")

    def refunds(name):
        return run_chain(REFUND_STAGES, texts[name], model, meter)

    paths = {label: (lambda name, label=label: attach(label)) for label in LABELS}
    paths["refunds"] = refunds
    fallback = lambda name: "for a person"         # noqa: E731
    chosen = [route(Answer(True, {"label": labels[n]}, [], 1), paths, fallback) for n in names]
    say("2 route     refunds -> the reply chain with its gate; the rest -> their file")
    ran = run_all([lambda n=n, c=c: c[1](n) for n, c in zip(names, chosen)], workers=4)
    chains = {n: r.value for n, r in zip(names, ran) if r.ok and hasattr(r.value, "state")}
    drafts = [n for n, c in chains.items() if c.state == "done"]
    stopped = [(n, c.why) for n, c in chains.items() if c.state == "stopped"]
    say(f"3 replies   {len(chains)} refund tickets: {len(drafts)} drafts, "
        f"{len(stopped)} stopped ({model.calls - asked} calls)")
    for name, why in stopped:
        say(f"            {name} stopped: {why}")
    summary = tests()
    say(f"4 tests     once: {summary}")
    result = agent(meter) if "failed" in summary else None
    return Night(labels, drafts, stopped, model.calls, summary, result)


def agent_job(registry, verifier, meter, say=print):
    """ONE agent, Level 6's guard and verification, on the same meter as everything else."""
    say("5 agent     one job, one agent, the same meter")
    say("            (a throwaway copy; our program types its yes)")
    guard = Guard([tool.name for tool in registry.tools.values() if tool.needs_ok])
    indent = lambda line: say(" " * 12 + line)       # noqa: E731

    def show(step, call, got):
        indent(f"step {step}  {call['name']} {call['args'].get('path', '')} "
               f"-> {got['content'].splitlines()[0]}")
    return run_agent(JOB, refund_model("claim")(), registry, max_steps=20,
                     approve=lambda call: True, report=show,
                     control=Control(meter, guard, verifier, say=indent))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-tokens", type=int, default=60_000)
    limit = parser.parse_args().max_tokens
    texts, workspace = tickets(), scratch()
    meter, model = SharedMeter(Limits(tokens=limit)), Counting(stand_in())
    print(f"one meter: {limit:,} tokens, shared by every part")

    def agent(meter):
        verifier = Verifier(workspace, feature=tasks.next_feature(workspace))
        return agent_job(precise_tools(workspace), verifier, meter)

    found = night(texts, model, meter, lambda: checkpoint.test_state(workspace)[0], agent)
    print("\nmorning report")
    counts = Counter(found.labels.values())
    print("  labels   " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    why = "; ".join(f"{n}: {w.split(': ', 1)[1]}" for n, w in found.stopped)
    print(f"  drafts   {len(found.drafts)} ready ({', '.join(found.drafts)}); "
          f"{len(found.stopped)} stopped ({why})")
    if found.agent:
        report = found.agent.report
        print(f"  fix      {report.last_check}")
        print(f"           {report.why}; {found.agent.steps} steps")
    print(f"  spent    {meter.calls} model calls, {meter.budget.spent:,} of {limit:,} tokens "
          f"(estimate): ONE limit")


if __name__ == "__main__":
    main()
