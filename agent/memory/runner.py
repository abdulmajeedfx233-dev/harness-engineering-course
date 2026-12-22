"""The Level 5 commands: run with memory, resume, init, sessions, status, revert, tidy-notes."""
import glob
import json
import os
import shutil

from agent.control import stop as stop_report
from agent.control.control import build, parse_control
from agent.control.policy import Limits
from agent.loop import run_agent
from agent.memory import checkpoint, tasks
from agent.memory.notes import NoteStore, tidy
from agent.memory.resume import prepare
from agent.memory.session import SessionLog, read_events, replay, summary
from agent.memory.tools import add_memory_tools, parse_parts, tool_names
from agent.providers.scripted import ScriptedToolModel
from agent.transcript import Transcript

CHANGING = ("replace_text", "create_file", "mark_feature", "run_command")
INDEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory_index.json")


def session_file(ws, session):
    return os.path.join(ws, ".agent", "sessions", session + ".jsonl")


def all_events(ws):
    events = []
    for path in sorted(glob.glob(os.path.join(ws, ".agent", "sessions", "*.jsonl"))):
        events.extend(read_events(path)[0])
    return events


def load_vectors():
    with open(INDEX, encoding="utf-8") as f:
        return json.load(f)["vectors"]


def setup_tools(ws, toolset, parts, session, log=None):
    """toolset(ws) plus protected paths, the seen-list hook and the memory tools. Returns (registry, extra characters)."""
    from agent import cli
    registry = toolset(ws)
    editor = getattr(registry, "editor", None)
    if editor:
        editor.protected = tasks.PROTECTED
        if log:
            editor.on_seen = lambda path, digest: log.append("seen", path=path, digest=digest)
    extra = add_memory_tools(registry, ws, parts, session, os.path.join(cli.PROJECT, "agent", "skills"))
    return registry, extra


def end_of_session(ws, parts, session, result, commits, before_features, baseline, log, print_fn):
    """Features on: print them and the tests, write the diary, commit it. Notes: say how many are live."""
    if "features" not in parts:
        return
    summary_text, _ = checkpoint.test_state(ws)
    print_fn("features now:")
    for row in tasks.rows(ws):
        print_fn("  " + row)
    print_fn(f"tests now: {summary_text}")
    after = {f["id"]: f["status"] for f in tasks.load(ws)}
    changed = [f"{i} {before_features[i]} -> {after[i]}" for i in after if before_features.get(i) != after[i]]
    task = log_task(ws, session)
    tasks.append_progress(ws, tasks.progress_entry(session, task, result.steps, commits, changed, summary_text,
                                                   tasks.next_feature(ws)))
    print_fn("diary: entry added to PROGRESS.md")
    if "git" in parts and baseline:
        event = checkpoint.checkpoint(ws, session, result.steps, "session diary", baseline)
        if event:
            log.append(event["kind"], **{k: v for k, v in event.items() if k != "kind"})
            print_fn(f"checkpoint (diary): {event.get('commit', 'refused')}")


def log_task(ws, session):
    events, _ = read_events(session_file(ws, session))
    return replay(events).task


def start_checkpoints(ws, parts, session, log, print_fn, target):
    """Returns (baseline, after_step, commits list). Without git there is no baseline and no after_step."""
    commits = []
    if "git" not in parts:
        return None, None, commits
    baseline = checkpoint.test_state(ws)
    print_fn(f"baseline tests: {baseline[0]}")

    def after_step(step, calls):
        what = ", ".join(f"{c['name']} {target(c['args'])}".strip() for c in calls if c["name"] in CHANGING)
        event = checkpoint.checkpoint(ws, session, step, what or "changes", baseline)
        if not event:
            return
        log.append(event["kind"], **{k: v for k, v in event.items() if k != "kind"})
        if event["kind"] == "checkpoint":
            commits.append(event["commit"])
            print_fn(f"checkpoint after step {step}: {event['commit']} ({event['what']}; tests: {event['tests']})")
        else:
            print_fn(f"checkpoint REFUSED after step {step}: {len(event['new_failures'])} tests fail that passed at the start "
                     f"({', '.join(n.split('::')[-1] for n in event['new_failures'])}); tests: {event['tests']}; nothing committed")
    return baseline, after_step, commits


def make_repo(ws, print_fn):
    if not os.path.isdir(os.path.join(ws, ".git")):
        summary_text, _ = checkpoint.init_repo(ws)
        print_fn(f"repository: made the workspace its own, branch {checkpoint.BRANCH}, baseline commit ({summary_text})")


def report_line(print_fn, cli, step, call, result):
    """One line per step; a failed call shows its whole message, so the tool's own hint is visible."""
    lines = result["content"].splitlines() or [""]
    flag = "ERROR " if result["is_error"] else ""
    print_fn(f"step {step}  {call['name']} {cli.target(call['args'])} -> {flag}{lines[0]}")
    if result["is_error"]:
        for extra in lines[1:]:
            print_fn("    " + extra)


def parse_price(text):
    """'1,5' -> (1.0, 5.0): dollars per million tokens in and out. A price is typed, never assumed."""
    if text is None:
        return None
    try:
        price_in, price_out = (float(x) for x in text.split(","))
    except ValueError:
        raise ValueError("--price needs two numbers, like --price 1,5 (dollars per million tokens in, out)") from None
    return price_in, price_out


def limits_of(args, parts):
    """The four limits from the flags. --max-steps is the steps meter only when the budget part is on."""
    return Limits(steps=args.max_steps if "budget" in parts else None, tokens=args.max_tokens,
                  seconds=args.max_seconds, money=args.budget, price=parse_price(args.price))


def control_parts(args):
    """Which control parts the flags switch on. A budget flag switches the budget part on."""
    parts = parse_control(args.control) if args.control else set()
    if args.max_tokens or args.max_seconds or args.budget is not None:
        parts.add("budget")
    return parts


def limits_meta(limits):
    return {"steps": limits.steps, "tokens": limits.tokens, "seconds": limits.seconds,
            "money": limits.money, "price": limits.price}


def finish_report(result, ws, session, print_fn):
    """Print the stop report last, and save it next to the session log."""
    if result.report is None:
        return
    text = stop_report.render(result.report)
    path = stop_report.save(ws, session, text)
    print_fn("stop report:")
    for line in text.split("\n"):
        print_fn("  " + line)
    print_fn("saved: " + os.path.relpath(path, ws).replace(os.sep, "/"))


def run_command(args, input_fn, print_fn):
    from agent import cli
    try:
        parts = parse_parts(args.memory)
        wanted = control_parts(args)
        limits = limits_of(args, wanted)
    except ValueError as err:
        print_fn(str(err))
        return 2
    ws = args.workspace or os.path.join(os.environ.get("TEMP", "."), "example-shop-run")
    if not os.path.exists(os.path.join(ws, "shop")):
        cli.copy_project(ws)
    session = args.session or "s1"
    path = session_file(ws, session)
    if os.path.exists(path):
        print_fn(f"session {session} already exists in this workspace. Resume it, or pick another name.")
        return 2
    if "features" in parts and not os.path.exists(os.path.join(ws, tasks.FEATURES)):
        print_fn("this workspace has no features.json: run `python -m agent init --workspace ...` once first.")
        return 2
    print_fn(f"workspace: {args.workspace} (a copy; your real shop/ is never touched)")
    if "git" in parts:
        make_repo(ws, print_fn)
    print_fn(f"memory: {', '.join(p for p in ('log', 'git', 'features', 'notes', 'skills') if p in parts)}   session: {session}")
    before_files = cli.snapshot(ws)
    before_features = {f["id"]: f["status"] for f in tasks.load(ws)} if "features" in parts else {}
    replies, toolset = cli.SCRIPTS[args.script]
    log = SessionLog(path, session)
    registry, extra = setup_tools(ws, toolset, parts, session, log)
    system = cli.SYSTEM_PROMPT
    if parts & {"features", "notes", "skills"}:
        brief = tasks.startup_brief(ws, parts)
        system += "\n\n# Start-up brief\n" + brief.text
        print_fn(f"start-up brief: {brief.size:,} characters; the memory tools add {extra:,} characters of definitions to every request")
    baseline, after_step, commits = start_checkpoints(ws, parts, session, log, print_fn, cli.target)
    control = build(wanted, ws, limits, registry, say=print_fn) if wanted else None
    if control and after_step:                               # Level 6: the report names the last save point
        control.saved = checkpoint.short(ws)
        checkpoint_step = after_step

        def after_step(step, calls):
            checkpoint_step(step, calls)
            control.saved = commits[-1] if commits else control.saved

    def approve(call):
        return input_fn(cli.question(call)).strip().lower() == "y"

    def report(step, call, result):
        report_line(print_fn, cli, step, call, result)

    meta = {"script": args.script, "memory": sorted(parts), "max_steps": args.max_steps}
    if control:
        meta.update(control=sorted(wanted), limits=limits_meta(limits))
        print_fn(f"control: {', '.join(p for p in ('budget', 'guard', 'verify', 'plan', 'ask') if p in wanted)}")
    result = run_agent(args.task, cli.make_model(replies), registry, system=system, max_steps=args.max_steps,
                       approve=approve, transcript=Transcript(os.path.join(ws, "runs", "agent.jsonl")),
                       report=report, log=log, after_step=after_step, crash_in_tool=args.crash_in_tool, meta=meta,
                       control=control)
    print_fn(f"{result.stop} after {result.steps} steps: {result.text}")
    changed = [p for p, t in cli.snapshot(ws).items() if before_files.get(p) != t]
    print_fn("files changed in shop/: " + (", ".join(changed) if changed else "none"))
    end_of_session(ws, parts, session, result, commits, before_features, baseline, log, print_fn)
    finish_report(result, ws, session, print_fn)
    return 0 if result.stop == "done" else 1


def resume_command(args, input_fn, print_fn):
    from agent import cli
    ws = args.workspace
    path = session_file(ws, args.session)
    if not os.path.exists(path):
        print_fn(f"no session called {args.session} in {ws}")
        return 2
    events, _ = read_events(path)
    rep0 = replay(events)
    if rep0.finished:
        print_fn(f"session {args.session} already finished ({rep0.stop} after {rep0.steps} steps): nothing to resume")
        return 0
    parts = set(rep0.start["memory"])
    script = rep0.start["script"]
    replies, toolset = cli.SCRIPTS[script]
    registry, extra = setup_tools(ws, toolset, parts, args.session)
    rep, resume, lines, torn = prepare(ws, path, registry)
    log = SessionLog(path, args.session)                  # drops a half line at the end, then appends
    editor = getattr(registry, "editor", None)
    if editor:
        editor.on_seen = lambda p, d: log.append("seen", path=p, digest=d)
    for line in ([ "the last line of the log was cut in half: dropped it"] if torn else []) + lines:
        print_fn(line)
    log.append("resume", replies=len(rep.replies), results=len(rep.results), seen=len(rep.seen))
    before_files = cli.snapshot(ws)
    before_features = {f["id"]: f["status"] for f in tasks.load(ws)} if "features" in parts else {}
    baseline, after_step, commits = start_checkpoints(ws, parts, args.session, log, print_fn, cli.target)

    def approve(call):
        return input_fn(cli.question(call)).strip().lower() == "y"

    def report(step, call, result):
        report_line(print_fn, cli, step, call, result)

    model = cli.make_model(replies, start=len(rep.replies))
    control = None
    if rep.start.get("control"):                              # Level 6: a crash is not a free refill
        saved = rep.start["limits"]
        price = tuple(saved["price"]) if saved["price"] else None
        limits = Limits(saved["steps"], saved["tokens"], saved["seconds"], saved["money"], price)
        control = build(set(rep.start["control"]), ws, limits, registry, say=print_fn)
        control.catch_up(events, registry.definitions(), rep.system)
    result = run_agent(rep.task, model, registry, system=rep.system, max_steps=rep.start.get("max_steps", args.max_steps),
                       approve=approve, transcript=Transcript(os.path.join(ws, "runs", "agent.jsonl")), report=report,
                       log=log, resume=resume, after_step=after_step, control=control)
    print_fn(f"{result.stop} after {result.steps} steps: {result.text}")
    now, _ = read_events(path)
    done = replay(now)
    print_fn(f"model calls: {len(rep.replies)} before the stop + {len(done.replies) - len(rep.replies)} after = {len(done.replies)}")
    print_fn(f"tools run: {len(rep.results)} before + {len(done.results) - len(rep.results)} after = {len(done.results)}")
    reference = args.reference or os.path.join(cli.PROJECT, "runs", "v04")
    print_fn(compare_shop(ws, reference))
    end_of_session(ws, parts, args.session, result, commits, before_features, baseline, log, print_fn)
    finish_report(result, ws, args.session, print_fn)
    return 0 if result.stop == "done" else 1


def compare_shop(ws, reference):
    if not os.path.isdir(os.path.join(reference, "shop")):
        return "no reference run to compare the shop files with"
    same = True
    for name in sorted(os.listdir(os.path.join(reference, "shop"))):
        if name.endswith(".py"):
            with open(os.path.join(reference, "shop", name), "rb") as a, open(os.path.join(ws, "shop", name), "rb") as b:
                same &= a.read() == b.read()
    return f"shop files equal the finished run in {os.path.relpath(reference, os.getcwd()).replace(os.sep, '/')}: {'yes' if same else 'NO'}"


def init_command(args, print_fn):
    from agent import cli
    ws = args.workspace
    if not os.path.exists(os.path.join(ws, "shop")):
        cli.copy_project(ws)
    print_fn(f"workspace: {args.workspace}")
    if os.path.exists(os.path.join(ws, tasks.FEATURES)):
        print_fn("already set up: features.json exists. Nothing changed.")
        return 0
    print_fn("setting up (once): the feature list, each item's check run now")
    tasks.setup(ws, print_fn)
    print_fn(f"diary: {tasks.PROGRESS} created")
    summary_text, _ = checkpoint.init_repo(ws)
    print_fn(f"repository: its own, branch {checkpoint.BRANCH}, baseline commit {checkpoint.short(ws)} ({summary_text})")
    return 0


def sessions_command(args, print_fn):
    ws = args.workspace
    paths = sorted(glob.glob(os.path.join(ws, ".agent", "sessions", "*.jsonl")))
    if args.detail:
        return detail(ws, args.detail, print_fn)
    if not paths:
        print_fn("no sessions yet")
        return 0
    for path in paths:
        events, torn = read_events(path)
        s = summary(events)
        name = os.path.basename(path)[:-6]
        line = f"{name}: {s['status']}"
        if s["stop"]:
            line += f" ({s['stop']})"
        line += f"; {s['replies']} model replies, {s['results']} tool results"
        for call_name, call_args, started in s["open"]:
            target_ = call_args.get("path") or call_args.get("command") or ""
            line += f", 1 call {'started but not finished' if started else 'asked for but never started'} ({call_name} {target_})".replace("  ", " ")
        line += f"; checkpoints {s['checkpoints']}" + (f", refused {s['refused']}" if s["refused"] else "")
        print_fn(line + (" (last line was cut off)" if torn else ""))
    return 0


def detail(ws, session, print_fn):
    events, _ = read_events(session_file(ws, session))
    s = summary(events)
    calls, starts, rows = {}, {}, []
    for e in events:
        if e["kind"] == "reply":
            for c in e["tool_calls"]:
                calls[c["id"]] = c
        elif e["kind"] == "tool_start":
            starts[e["call"]["id"]] = e["time"]
        elif e["kind"] == "tool_result":
            r = e["result"]
            c = calls[r["tool_call_id"]]
            rows.append((c["name"], json.dumps(c["args"], sort_keys=True), r["content"], e["time"] - starts.get(c["id"], e["time"])))
    print_fn(f"{session}: {s['status']}" + (f" ({s['stop']})" if s["stop"] else "") + f"; {s['events']} events")
    run_len, start = 0, 0
    best = (0, 0)
    for i, row in enumerate(rows):
        if i and row[:3] == rows[i - 1][:3]:
            run_len += 1
        else:
            run_len, start = 1, i
        if run_len > best[0]:
            best = (run_len, start)
    count, first = best
    print_fn(f"longest run of one call with one result: {count} times")
    if count > 1:
        name, args_json, content, _ = rows[first]
        group = rows[first:first + count]
        print_fn(f"  the call: {name} {args_json}")
        print_fn(f"  the result each time: {content.splitlines()[0]}")
        print_fn(f"  seconds inside those calls: {sum(g[3] for g in group):.1f}; characters sent back: {count} x {len(content)} = {count * len(content):,}")
    return 0


def status_command(args, print_fn):
    ws = args.workspace
    parts = parse_parts(args.memory or "all")
    brief = tasks.startup_brief(ws, parts)
    print_fn(brief.text)
    print_fn(f"\nstart-up brief: {brief.size:,} characters")
    return 0


def revert_command(args, print_fn):
    ws = args.workspace
    before = checkpoint.test_state(ws)[0]
    print_fn(f"tests before: {before}")
    top = checkpoint.revert(ws)
    summary_text, _ = checkpoint.test_state(ws)
    print_fn(f"reset to the last checkpoint {top}: {checkpoint.last_commits(ws, 1)[0]}")
    print_fn(f"tests now: {summary_text}")
    print_fn("working folder clean: " + ("yes" if not checkpoint.git(ws, "status", "--porcelain") else "NO"))
    return 0


def tidy_command(args, print_fn):
    ws = args.workspace
    _, failing = checkpoint.test_state(ws)
    findings, counts = tidy(ws, failing, all_events(ws), load_vectors(), dry_run=args.dry_run, tool_names=NAMES_FOR_AUDIT)
    if args.dry_run:
        print_fn("dry run: nothing is changed")
    for f in findings:
        print_fn(f"{f['id']}  {f['kind']:<9} {f['why']}")
    print_fn(f"archived {counts['archived']}, merged {counts['merged']}, quarantined {counts['quarantined']}, capped {counts['capped']}"
             + ("" if args.dry_run else "; nothing deleted: they moved to .agent/notes-archive.jsonl"))
    return 0


NAMES_FOR_AUDIT = ("find_files", "search_text", "view_file", "replace_text", "create_file", "run_tests", "run_command",
                   "mark_feature", "write_note", "read_notes", "load_skill")
