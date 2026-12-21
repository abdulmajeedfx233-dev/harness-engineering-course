"""Level 3 file tools: look at part of a file, change one spot, make a new file."""
import ast
import difflib
import hashlib
import os

from agent.tools.fs import Workspace
from agent.tools.limits import numbered

VIEW_LINES = 100     # the most lines one view shows


def python_problem(path, text):
    """None if Python can read the text, or a short reason why it can't."""
    if not path.endswith(".py"):
        return None
    try:
        ast.parse(text)                    # read the code without running it
    except SyntaxError as err:
        return f"{err.msg}, line {err.lineno}"
    return None


def near_miss(text, old_text):
    """A hint for a failed match: is its first line there, but spaced differently?"""
    wanted = old_text.strip().splitlines()[0].strip()
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip() == wanted:
            return (f"Line {number} has the same words. Check the spaces, "
                    "and the lines after it.")
    return "View the file again and copy the lines exactly."


def places(text, piece):
    """The line numbers where piece starts, from top to bottom."""
    lines = []
    spot = text.find(piece)                # a position, or -1 if it isn't there
    while spot != -1:
        lines.append(text[:spot].count("\n") + 1)
        spot = text.find(piece, spot + 1)
    return lines


def digest(text):
    """A fingerprint of a file's text: sha256, the first 12 hex characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


class Editor:
    def __init__(self, root, protected=()):
        self.workspace = Workspace(root)   # the same fence as in Level 2
        self.seen = {}                     # path -> fingerprint of the text when last viewed (Level 5: not the text)
        self.protected = tuple(protected)  # paths the harness keeps for itself
        self.on_seen = None                # called as on_seen(path, fingerprint) after every view and save

    def note_seen(self, path, text):
        self.seen[path] = digest(text)
        if self.on_seen:
            self.on_seen(path, self.seen[path])

    def restore_seen(self, path, fingerprint):
        """Resume: put back what the killed process knew."""
        self.seen[path] = fingerprint

    def refuse_protected(self, path):
        clean = path.replace("\\", "/")
        while clean.startswith("./"):
            clean = clean[2:]
        for kept in self.protected:
            if clean == kept or (kept.endswith("/") and clean.startswith(kept)):
                raise ValueError(f"{path} is kept by the harness. Use mark_feature to ask for a check.")

    def edit_applied(self, path, old_text, new_text):
        """Resume check for a replace_text in doubt: is the new text there once, and the old text gone?"""
        text = self.load(path)
        if "\r\n" in text:
            old_text, new_text = old_text.replace("\n", "\r\n"), new_text.replace("\n", "\r\n")
        if text.count(new_text) != 1:
            return False
        return old_text not in text.replace(new_text, "")

    def file_created(self, path, content):
        """Resume check for a create_file in doubt: the file exists with exactly that text."""
        full = self.workspace.path(path)
        if not os.path.isfile(full):
            return False
        with open(full, encoding="utf-8", newline="") as f:
            return f.read() == content

    def load(self, path):
        full = self.workspace.path(path)
        if not os.path.isfile(full):
            raise ValueError(f"there is no file called {path}" + self.did_you_mean(path))
        with open(full, encoding="utf-8", newline="") as f:
            return f.read()                # newline="" keeps the line endings as they are

    def save(self, path, text):
        full = self.workspace.path(path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        self.note_seen(path, text)         # the model knows this version now

    def did_you_mean(self, path):
        """The closest real name in the same folder, if there is one."""
        folder, name = os.path.split(path)
        real = self.workspace.path(folder)
        if not os.path.isdir(real):
            return ""
        close = difflib.get_close_matches(name, os.listdir(real), n=1)
        if not close:
            return ""
        return "\nDid you mean " + os.path.join(folder, close[0]).replace("\\", "/") + "?"

    def view_file(self, path, start=1):
        """Show up to 100 lines, numbered, and say which part this is."""
        text = self.load(path)
        self.note_seen(path, text)
        lines = text.splitlines()
        if start < 1 or start > max(len(lines), 1):
            raise ValueError(f"start must be between 1 and {len(lines)}, "
                             f"because {path} has {len(lines)} lines")
        part = lines[start - 1:start - 1 + VIEW_LINES]
        last = start - 1 + len(part)
        head = f"{path}, lines {start} to {last} of {len(lines)}"
        if last < len(lines):
            head += f". To see more, use start={last + 1}"
        return head + "\n" + numbered(part, start)

    def replace_text(self, path, old_text, new_text):
        """Change one spot. If anything is unclear, change nothing and say why."""
        self.refuse_protected(path)
        text = self.fresh(path)
        if "\r\n" in text:                # a Windows file: use its line endings
            old_text = old_text.replace("\n", "\r\n")
            new_text = new_text.replace("\n", "\r\n")
        spot = self.only_match(path, text, old_text)
        changed = text[:spot] + new_text + text[spot + len(old_text):]
        problem = python_problem(path, changed)
        if problem and not python_problem(path, text):      # this edit would break it
            raise ValueError(f"this edit would break {path}. Nothing was changed.\n"
                             f"Python says: {problem}")
        self.save(path, changed)
        return self.around(path, changed, spot, new_text)

    def fresh(self, path):
        """The file's text, if it's still the text the model saw."""
        text = self.load(path)
        if path not in self.seen:
            raise ValueError(f"you have not viewed {path}. Nothing was changed.\n"
                             "View it first, then change it.")
        if self.seen[path] != digest(text):
            raise ValueError(f"{path} has changed since you viewed it. "
                             "Nothing was changed.\nView it again, then change it.")
        return text

    def only_match(self, path, text, old_text):
        """Where old_text starts, if it's there exactly once."""
        if not old_text.strip():
            raise ValueError("old_text is empty: copy the lines you want to change")
        lines = places(text, old_text)
        if not lines:
            raise ValueError(f"old_text is not in {path}. Nothing was changed.\n"
                             + near_miss(text, old_text))
        if len(lines) > 1:
            raise ValueError(f"old_text is in {path} {len(lines)} times, on lines {lines}. "
                             "Nothing was changed.\nAdd the line above or below it, "
                             "so that only one place fits.")
        return text.index(old_text)

    def around(self, path, text, spot, new_text):
        """What the changed place looks like now, with two lines on each side."""
        first = text[:spot].count("\n") + 1
        last = first + new_text.rstrip("\n").count("\n")
        lines = text.splitlines()
        start = max(first - 2, 1)
        return (f"changed one place in {path}. It now reads:\n"
                + numbered(lines[start - 1:last + 2], start))

    def create_file(self, path, content):
        """Only for new files: an existing file is never replaced."""
        self.refuse_protected(path)
        if os.path.exists(self.workspace.path(path)):
            raise ValueError(f"{path} already exists. Nothing was changed.\n"
                             "Use replace_text to change it.")
        problem = python_problem(path, content)
        if problem:
            raise ValueError(f"Python can't read this text. Nothing was created.\n"
                             f"Python says: {problem}")
        self.save(path, content)
        return f"created {path} with {len(content.splitlines())} lines"
