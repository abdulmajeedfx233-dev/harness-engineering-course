"""Shared by the Level 4 demos: run the 'help text everywhere' job with a window policy."""
import tempfile

from agent.cli import copy_project
from agent.context.checks import needs_check
from agent.context.clearing import ClearRule
from agent.context.window import Window
from agent.demo_edit import HELP_EVERYWHERE
from agent.loop import run_agent
from agent.providers.scripted import ScriptedToolModel
from agent.tools.precise import precise_tools

TASK = "Add help text to every function in shop/."


def run_job(system="", limit=None, clear=None, compact_at=None, keep_tail=4, workspace=None,
            max_steps=20, policy=None):
    """One run of the job with the prepared answers. clear is a ClearRule or None.
    Returns a dict with the result, the model, the window, the workspace and the needs check."""
    workspace = workspace or copy_project(tempfile.mkdtemp())
    window = policy(workspace) if policy else Window(system, limit, clear, compact_at, keep_tail)
    model = ScriptedToolModel(HELP_EVERYWHERE)
    result = run_agent(TASK, model, precise_tools(workspace), max_steps=max_steps,
                       approve=lambda call: True, window=window)
    requests = window.requests
    return {"result": result, "model": model, "window": window, "workspace": workspace,
            "requests": requests, "needs": needs_check(requests, HELP_EVERYWHERE),
            "sizes": window.sizes()}


def every_step(keep):
    """Keep the newest `keep` results and clear the rest at every step."""
    return ClearRule(0, 0, keep)


def v4_policy(workspace):
    """The whole Level 4 policy, exactly as `python -m agent run --window` builds it."""
    from agent.cli import make_window
    return make_window(workspace)


def fresh_total(run):
    """Characters in all requests that the request before did not already start with."""
    from agent.context.prefix import layout, request_rows
    window = run["window"]
    rows = request_rows([layout(q, window.tools) for q in run["requests"]])
    return rows, sum(length - shared for length, shared in rows)


def units(rows):
    """Plain and cached units from the dated multipliers, or None if a figure is unread."""
    from agent.context.prefix import PRICES, cache_units, minimum_chars
    return cache_units(rows, PRICES["write_5m"], PRICES["read"], minimum_chars())


def without_help(workspace):
    """How many functions in the workspace's shop/ still have no help text."""
    import ast
    import os
    count = 0
    folder = os.path.join(workspace, "shop")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                for node in ast.walk(ast.parse(f.read())):
                    if isinstance(node, ast.FunctionDef) and ast.get_docstring(node) is None:
                        count += 1
    return count
