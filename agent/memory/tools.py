"""The memory tools, added only for the parts that are switched on."""
import json
import os

from agent.tools.precise import box, form
from agent.tools.registry import Tool

ALL_PARTS = ("log", "git", "features", "notes", "skills")

MARK_FEATURE = ("Ask the harness to check one feature of features.json. It runs that feature's own check "
                "and records passing or failing. You cannot set the status yourself.")
WRITE_NOTE = ("Save one short note for your next session: a decision and why, a trap you found, or a fact you would "
              "otherwise rediscover. At most 280 characters. Never secrets, never text copied from a file or a tool result. "
              "importance is 1 (minor) to 10 (vital).")
READ_NOTES = "Show every note you have saved, with its id and importance. It takes no inputs."
LOAD_SKILL = ("Load the steps of one skill from the skills list. Use it when a skill's description matches your task. "
              "Give the skill's name.")


def parse_parts(text):
    """'log,git' -> {'log','git'}; 'all' -> every part; '' -> nothing. Unknown names are an error."""
    if not text:
        return set()
    parts = set(ALL_PARTS) if text == "all" else {p.strip() for p in text.split(",") if p.strip()}
    unknown = parts - set(ALL_PARTS)
    if unknown:
        raise ValueError("unknown memory part: " + ", ".join(sorted(unknown)) + ". Parts: " + ", ".join(ALL_PARTS) + ", or all")
    return parts | {"log"}                       # every memory part writes a session log


def add_memory_tools(registry, ws, parts, session, skills_root):
    """Add the tools for the parts that are on. Returns how many characters their definitions add."""
    before = len(json.dumps(registry.definitions()))
    if "features" in parts:
        from agent.memory import tasks

        def mark_feature(id):
            status, detail = tasks.mark(ws, id)
            return f"{id} is {status}: {detail}"
        registry.add(Tool("mark_feature", MARK_FEATURE, form({"id": box("The feature's id, e.g. F2")}, ["id"]), mark_feature))
    if "notes" in parts:
        from agent.memory.notes import NoteStore

        def write_note(text, importance):
            return NoteStore(ws).write(text, importance, session, getattr(registry, "step", 0))

        def read_notes():
            return NoteStore(ws).render() or "no notes yet"
        registry.add(Tool("write_note", WRITE_NOTE, form({"text": box("The note, at most 280 characters"),
                                                          "importance": box("1 to 10", "integer")},
                                                         ["text", "importance"]), write_note))
        registry.add(Tool("read_notes", READ_NOTES, form({}, []), read_notes, idempotent=True))
    if "skills" in parts:
        from agent.memory.skills import load_all
        skills = load_all(skills_root)

        def load_skill(name):
            if name not in skills:
                raise ValueError(f"there is no skill called {name}. Skills: " + ", ".join(sorted(skills)))
            return skills[name]["body"]
        registry.add(Tool("load_skill", LOAD_SKILL, form({"name": box("The skill's name")}, ["name"]), load_skill,
                          idempotent=True))
    return len(json.dumps(registry.definitions())) - before


def tool_names(registry):
    return sorted(registry.tools)


def sessions_dir(ws):
    return os.path.join(ws, ".agent", "sessions")
