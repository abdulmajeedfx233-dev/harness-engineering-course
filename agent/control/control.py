"""The one object the loop knows. A hook returns nothing, Say(text) or Stop(reason, text)."""
import json
import os
import time

from agent.control.loopguard import Guard
from agent.control.plan import FAILED, Plan, plan_tool
from agent.control.policy import Meter, request_tokens
from agent.control.stop import REASONS, Say, Stop, StopReport, ask_person_tool
from agent.control.verify import PASS, Verifier
from agent.memory import tasks
from agent.schema import ToolReply

PARTS = ("budget", "guard", "verify", "plan", "ask")
WRAP_UP = ("[harness] Time to wrap up: this is your last call, because the {name} limit "
           "leaves room for one more step only. Do not call tools. Say what you did, "
           "what is left, and what you would try next.")


def parse_control(text):
    """'guard,verify' -> {'guard','verify'}; 'all' -> every part. Unknown: an error."""
    parts = set(PARTS) if text == "all" else {p.strip() for p in text.split(",") if p.strip()}
    unknown = parts - set(PARTS)
    if unknown:
        raise ValueError("unknown control part: " + ", ".join(sorted(unknown))
                         + ". Parts: " + ", ".join(PARTS) + ", or all")
    return parts


def pairs(conv):
    """(call, result) for every tool call that got an answer, in order."""
    calls, rows = {}, []
    for message in conv.messages:
        for call in message.get("tool_calls", []):
            calls[call["id"]] = call
        if message["role"] == "tool" and message["tool_call_id"] in calls:
            rows.append((calls[message["tool_call_id"]], message))
    return rows


def tried_text(rows):
    """Each different call with its count and last result; the most repeated first."""
    groups = {}
    for call, result in rows:
        key = (call["name"], json.dumps(call["args"], sort_keys=True))
        count = groups.get(key, (0, ""))[0] + 1
        first = (result["content"].splitlines() or [""])[0]
        groups[key] = (count, first if len(first) <= 28 else first[:25] + "...")
    ranked = sorted(groups.items(), key=lambda item: -item[1][0])
    shown = [f"{key[0]} x{count} -> {last}" for key, (count, last) in ranked[:3]]
    more = f"; +{len(ranked) - 3} more" if len(ranked) > 3 else ""
    return "; ".join(shown) + more or "nothing"


def words_of(conv):
    """The agent's last words: the last assistant message that has any text."""
    for message in reversed(conv.messages):
        if message["role"] == "assistant" and message["content"].strip():
            return message["content"].strip()
    return ""


class Control:
    """Meter, guard, verifier and plan behind one set of hooks. A part that is None is off."""

    def __init__(self, meter=None, guard=None, verifier=None, plan=None, say=print):
        self.meter, self.guard, self.verifier = meter, guard, verifier
        self.plan, self.say = plan, say
        self.landing = ""     # the meter that asked for the goodbye call, once it has
        self.later = []       # harness messages waiting for a free turn
        self.saved = "none"   # the last good save point: set by whoever makes commits

    def said(self, move):
        """Show a harness message on the terminal as it is added."""
        if isinstance(move, Say):
            self.say("harness: " + move.text.removeprefix("[harness] "))
        return move

    def start(self):
        """Before the first step: the check must be able to run, or the run does not start."""
        move = self.verifier.start() if self.verifier else None
        found = FAILED.search(self.verifier.summary) if self.verifier and self.plan else None
        if found and self.plan.failures is None:
            self.plan.failures = int(found.group(1))   # the plan's first surprise compares
        return move

    def before_step(self, step, conv, definitions):
        """H1: can we afford this step? Go, land (a last call, no tools) or stop (no call)."""
        if not self.meter:
            return None
        verdict, name = self.meter.room(step, conv.to_request(), definitions)
        if verdict != "go" and step == 1:
            gauges = self.meter.gauges(step, conv.to_request(), definitions)
            each = {g[0]: g[2] for g in gauges}[name]
            return Stop("out_of_budget", f"limit too small: one step needs about "
                        f"{each:,.4g} {name}")
        if verdict == "stop":
            return Stop("out_of_budget", f"out of {name}: not even one more step fits")
        self.meter.begin()
        if verdict == "land":
            self.landing = name
            return self.said(Say(WRAP_UP.format(name=name)))
        return None

    def after_reply(self, step, request, definitions, reply):
        """H2: count the reply. The goodbye call always ends the run here, with no tool run."""
        if self.meter:
            self.meter.record(request_tokens(request, definitions), reply)
        if not self.landing:
            return None
        if self.verifier and self.verifier.check_now().state == PASS:
            return Stop("done", reply.text)
        return Stop("out_of_budget", f"landed: the {self.landing} limit left room for "
                    "one more step only")

    def on_done(self, step, text):
        """H3: the model says done. The verifier may send it back."""
        return self.said(self.verifier.on_done(text)) if self.verifier else None

    def after_tools(self, step, calls, results):
        """H4: a step is done. A stop beats a message; the guard speaks before the plan."""
        if self.meter:
            self.meter.step_done()
        moves, self.later = self.later, []
        if self.guard:
            moves.append(self.guard.look(step, calls, results))
        if self.plan:
            moves.append(self.plan.saw(calls, results, step))
        moves = [move for move in moves if move]
        for call in calls:
            if call["name"] == "ask_person":
                moves.insert(0, Stop("needs_person", call["args"].get("question", "")))
        stops = [move for move in moves if isinstance(move, Stop)]
        if stops:
            return stops[0]
        self.later = moves[1:]
        return self.said(moves[0]) if moves else None

    def last_check(self, reason, text):
        """What the check says: the last verdict, or one now. A dead check says why."""
        if not self.verifier:
            return "no check ran (the verify part is off)"
        if self.verifier.last is None:
            if reason == "check_broken":
                return "cannot_tell: " + text
            self.verifier.last = self.verifier.verdict()
        return f"{self.verifier.last.state}: {self.verifier.last.evidence}"

    def report(self, reason, text, steps, conv):
        """The stop report: eight lines, written from the history, never by the model."""
        rows = pairs(conv)
        meaning, nxt = REASONS.get(reason, ("it ended", "Read the log."))
        if reason == "done" and not self.verifier:
            meaning = "the model said done; no check ran"
        goal = "none checked (the verify part is off)"
        if self.verifier:
            goal = "no test fails that passed at the start"
            if self.verifier.feature:
                goal = f"{self.verifier.feature['id']} {self.verifier.feature['title']}"
        files = sorted({c["args"]["path"] for c, r in rows
                        if c["name"] in ("replace_text", "create_file") and not r["is_error"]})
        words = words_of(conv)
        return StopReport(
            why=f"{reason}: {meaning}" + (f" ({text})" if text and reason != "done" else ""),
            asked=f"{conv.messages[0]['content']} | goal: {goal}",
            last_check=self.last_check(reason, text),
            changed=", ".join(files or ["no files"]) + f"; last save point: {self.saved}",
            tried=tried_text(rows),
            spent=self.meter.spent_text(steps) if self.meter else f"steps {steps} (no limit)",
            it_says=f'"{words}" (its own words, not checked)' if words else "nothing",
            next=nxt if nxt else text)

    def catch_up(self, events, definitions=(), system=""):
        """A resumed run: count again what the log shows, so a crash is not a free refill."""
        messages, calls, results, step = [], [], [], 0
        for event in events:
            kind = event["kind"]
            if kind == "start":
                messages = [{"role": "user", "content": event["task"]}]
            elif kind == "reply":
                self.replay_step(step, calls, results)
                head = [{"role": "system", "content": system}] if system else []
                request = head + messages
                if self.meter:
                    reply = ToolReply(event["text"], event["tool_calls"])
                    self.meter.record(request_tokens(request, definitions), reply)
                step, calls, results = event["step"], event["tool_calls"], []
                messages.append({"role": "assistant", "content": event["text"],
                                 "tool_calls": calls})
            elif kind == "tool_result":
                results.append(event["result"])
                messages.append(event["result"])
            elif kind == "harness_message":
                self.replay_message(event["text"])
                messages.append({"role": "user", "content": event["text"]})
        self.replay_step(step, calls, results)
        if self.meter and events:
            self.meter.carried = events[-1]["time"] - events[0]["time"]

    def replay_step(self, step, calls, results):
        if self.guard and calls and len(calls) == len(results):
            self.guard.look(step, calls, results)

    def replay_message(self, text):
        if text.startswith("[harness] Not done yet") and self.verifier:
            self.verifier.refusals += 1
        if text.startswith("[harness] Time to wrap up"):
            self.landing = "limit"


def build(parts, ws, limits, registry, say=print, clock=time.monotonic):
    """Make the Control for the parts that are on, and add the tools those parts need."""
    meter = Meter(limits, clock) if "budget" in parts else None
    tools = registry.tools.values()
    guard = None
    if "guard" in parts:
        changing = [t.name for t in tools if t.needs_ok]
        guard = Guard(changing, [t.name for t in tools if t.waits])
    verifier = None
    if "verify" in parts:
        has_list = os.path.exists(tasks.path_of(ws))
        verifier = Verifier(ws, feature=tasks.next_feature(ws) if has_list else None)
    plan = Plan() if "plan" in parts else None
    if plan:
        registry.add(plan_tool(plan))
    if "ask" in parts:
        registry.add(ask_person_tool())
    return Control(meter, guard, verifier, plan, say)
