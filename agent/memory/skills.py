"""Skills: named, described procedures kept in folders. Names and descriptions are shown every step;
a body is read only when it is asked for."""
import os


def parse(folder):
    """One skill from folder/SKILL.md: front matter between --- lines (name, description), then the body."""
    path = os.path.join(folder, "SKILL.md")
    with open(path, encoding="utf-8") as f:
        lines = f.read().replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path}: the file must start with a --- line")
    end = lines.index("---", 1) if "---" in lines[1:] else -1
    if end == -1:
        raise ValueError(f"{path}: the front matter has no closing --- line")
    meta = {}
    for line in lines[1:end]:
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    folder_name = os.path.basename(os.path.normpath(folder))
    if meta.get("name") != folder_name:
        raise ValueError(f"{path}: name must equal the folder name ({folder_name}), not {meta.get('name')!r}")
    if not meta.get("description"):
        raise ValueError(f"{path}: a skill without a description is refused: the description is how it is found")
    extras = sorted(n for n in os.listdir(folder) if n != "SKILL.md")
    return {"name": meta["name"], "description": meta["description"],
            "body": "\n".join(lines[end + 1:]).strip(), "extra_files": extras}


def load_all(root):
    skills = {}
    for name in sorted(os.listdir(root)):
        folder = os.path.join(root, name)
        if os.path.isdir(folder) and os.path.exists(os.path.join(folder, "SKILL.md")):
            skills[name] = parse(folder)
    return skills


def index_text(skills):
    """What is shown in every request: one line per skill."""
    return "\n".join(f"- {s['name']}: {s['description']}" for s in skills.values())


def rank(task_vec, skills, vectors):
    """[(score, name)] best first: cosine of the task with each description (saved vectors)."""
    from agent.context.meaning import cosine
    scored = [(cosine(task_vec, vectors[s["description"]]), s["name"]) for s in skills.values()]
    return sorted(scored, reverse=True)
