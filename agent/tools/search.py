"""Level 3 search tools: find the right place without reading everything."""
import os

from agent.tools.fs import Workspace

MAX_MATCHES = 20     # more than this, and the model should ask a better question
MAX_LINE = 160       # one very long line must not fill the window
SKIP = ("__pycache__", "runs")


def shortlist(matches, nothing):
    """The first few matches, with the total first, so nothing is hidden quietly."""
    if not matches:
        return nothing
    head = f"{len(matches)} found"
    if len(matches) > MAX_MATCHES:
        head += (f", showing the first {MAX_MATCHES}. "
                 "Search for something longer, or in one folder.")
    return "\n".join([head] + matches[:MAX_MATCHES])


class Search:
    def __init__(self, root):
        self.workspace = Workspace(root)

    def all_files(self, folder):
        """Every file under one folder, as short paths, in a fixed order."""
        top = self.workspace.path(folder)
        if not os.path.isdir(top):
            here = self.workspace.list_dir(".").split("\n")
            real = ", ".join(name for name in here if name.endswith("/"))
            raise ValueError(f"there is no folder called {folder}\nThe folders are: {real}")
        paths = []
        for where, folders, names in os.walk(top):
            folders[:] = sorted(f for f in folders if f not in SKIP and f[0] != ".")
            for name in sorted(names):
                full = os.path.join(where, name)
                paths.append(os.path.relpath(full, self.workspace.root).replace("\\", "/"))
        return paths

    def find_files(self, name, folder="."):
        """Files whose name contains this text."""
        matches = [path for path in self.all_files(folder) if name in os.path.basename(path)]
        return shortlist(matches, f"no file name contains '{name}'")

    def search_text(self, text, folder="."):
        """Lines that contain this text: path, line number, line."""
        matches = []
        for path in self.all_files(folder):
            with open(self.workspace.path(path), encoding="utf-8", errors="replace") as f:
                for number, line in enumerate(f, start=1):
                    if text in line:
                        matches.append(f"{path}:{number}: {line.strip()[:MAX_LINE]}")
        return shortlist(matches, f"no line contains '{text}'. The search worked; "
                                  "there is nothing to find.")
