"""Level 8 stand-ins: a worker and a lead. Both follow prepared rules on the text that is
really in their window. They cannot judge. The harness around them is the real part."""
import json
import re

from agent.providers.reactive import RuleModel
from agent.providers.scripted import answer, ask
from agent.team.brief import pack

GOAL = "Is each rounding in these files right for money?"
# a rounding mark on a line: round, quantize, ceil, floor, or two slashes (floor division)
MARK = re.compile(r"\bround\(|\.quantize\(|\bceil\(|\bfloor\(|/{2}")
VIEW = re.compile(r"^(\S+), lines (\d+) to (\d+) of (\d+)")
CAPITAL = re.compile(r"\b[A-Z][A-Z_]{2,}\b")


def in_window(messages):
    """{path: ({number: line}, total)} from every view_file result still in the window."""
    seen = {}
    for message in messages:
        head = VIEW.match(message["content"]) if message["role"] == "tool" else None
        if not head:
            continue
        lines, _ = seen.setdefault(head[1], ({}, int(head[4])))
        for row in message["content"].split("\n")[1:]:
            number, _, text = row.partition(" | ")
            if number.isdigit():
                lines[int(number)] = text
    return seen


def next_view(seen, path):
    """The next view_file call for one path, or None when the whole file is in the window."""
    if path not in seen:
        return {"path": path}
    lines, whole = seen[path]
    last = max(lines, default=0)
    return {"path": path, "start": last + 1} if last < whole else None


def uses(seen, path):
    """Files that a rounding line needs: a CAPITAL NAME on it that this file imports."""
    lines, _ = seen[path]
    text = "\n".join(lines[n] for n in sorted(lines))
    names = {c for line in lines.values() if MARK.search(line) for c in CAPITAL.findall(line)}
    found = []
    for module, imported in re.findall(r"^from ([\w.]+) import (.+)$", text, re.M):
        ours = module.split(".")[0] in ("shop", "agent")
        if names & set(re.findall(r"\w+", imported)) and ours:
            found.append(module.replace(".", "/") + ".py")
    return found


def verdict(path, line, note):
    """A prepared rule, not a judgement: money code that rounds down against its own note."""
    if not path.startswith("shop/"):
        return "not_money, no price or refund here"
    if "ROUND_DOWN" in line and "nearest" in note:
        return "wrong, rounds down but its own note says nearest cent"
    return "fine, rounds a half cent up as its note says"


def named_files(brief, messages):
    """([paths], {path: first line}) from the FILES line, or from the first search."""
    files = re.search(r"^FILES[^:]*: (.+)$", brief, re.M)
    if files:
        paths, spans = [], {}
        for word in files[1].split(", "):             # "path" or "path:35-134"
            path, _, span = word.partition(":")
            paths.append(path)
            if span:
                spans[path] = int(span.split("-")[0])
        return paths, spans
    hits = [m["content"] for m in messages
            if m["role"] == "tool" and " found" in m["content"][:12]]
    if not hits:
        return None, {}
    return list(dict.fromkeys(re.findall(r"^(\S+\.py):\d+:", hits[0], re.M)))[:5], {}


def audit_worker(call_id, messages):
    """Read what the brief names, follow the names a rounding line uses, report by rule."""
    brief = next(m["content"] for m in messages if m["role"] == "user")
    paths, spans = named_files(brief, messages)
    if paths is None:                      # no files named: search for the goal's word
        return ask(call_id, "search_text", {"text": "round"})
    seen = in_window(messages)
    for path, start in spans.items():      # a line range: one view from there
        if path not in seen:
            return ask(call_id, "view_file", {"path": path, "start": start})
    for path in paths:
        view = None if path in spans else next_view(seen, path)
        if view:
            return ask(call_id, "view_file", view)
    for path in paths:
        for more in uses(seen, path):
            if more not in seen:
                return ask(call_id, "view_file", {"path": more})
    rows = []
    for path in paths:
        lines, _ = seen[path]
        note = "\n".join(lines.values())
        rows += [f"{path}:{n} " + verdict(path, text, note)
                 for n, text in sorted(lines.items()) if MARK.search(text)]
    return answer(json.dumps({"places": rows, "not_done": []}))


def worker(brief=None):
    """The stand-in worker: one fresh RuleModel for each brief."""
    return RuleModel([], audit_worker)


def order_worker(call_id, messages):
    """Video 8's ending: look at the refund code, then ask for order 1042."""
    results = [m["content"] for m in messages if m["role"] == "tool"]
    if not results:
        return ask(call_id, "view_file", {"path": "shop/refunds.py"})
    if len(results) == 1:
        return ask(call_id, "get_order", {"order": 1042})
    if results[1].startswith("Unknown tool"):
        say = "could not check order 1042: no tool here can read orders"
        return answer(json.dumps({"places": ["shop/refunds.py:18 wrong, rounds down"],
                                  "not_done": [say]}))
    note = "order 1042 read: " + results[1].split("\n")[0]
    place = "shop/refunds.py:18 wrong, rounds down; " + note
    return answer(json.dumps({"places": [place], "not_done": []}))


def lead_model(goal=GOAL, room=8_000):
    """The stand-in lead: ask plain code for the list, send briefs, resend what died."""
    def parse(table):
        rows = {}
        for row in table.split("\n")[1:]:
            name, size, *numbers = row.split()
            rows[name] = (int(size), [int(n) for n in numbers])
        return rows

    def groups(rows):
        return pack([(name, size) for name, (size, _) in rows.items()], room)

    def send(call_id, parts):
        briefs = [{"goal": goal, "files": part} for part in parts]
        return ask(call_id, "spawn_agents", {"briefs": briefs})

    def lead(call_id, messages):
        results = [m["content"] for m in messages if m["role"] == "tool"]
        if not results:
            return ask(call_id, "find_rounding", {})
        rows = parse(results[0])
        if len(results) == 1:
            return send(call_id, groups(rows))
        if len(results) == 2:                  # read the reasons, write new briefs
            again = []
            for number in re.findall(r"^worker (\d+): (?!done)", results[1], re.M):
                first = groups(rows)[int(number) - 1]
                if len(first) > 1:             # a group that was too big: cut it in half
                    half = int(len(first) / 2 + 0.5)
                    again += [first[:half], first[half:]]
                else:                          # one long file: a range of 100 lines
                    start = max(1, rows[first[0]][1][0] - 49)
                    again.append([f"{first[0]}:{start}-{start + 99}"])
            return send(call_id, again)
        text = "\n".join(results[1:])
        reported = len(set(re.findall(r"^(\S+:\d+) (?:wrong|fine|not_money)", text, re.M)))
        wrong = re.findall(r"^(\S+:\d+) wrong", text, re.M)
        return answer(f"{reported} places reported. Wrong for money: {', '.join(wrong)}.")
    return RuleModel([], lead)
