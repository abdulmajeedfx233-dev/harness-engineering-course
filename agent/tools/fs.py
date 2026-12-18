"""File tools. They only touch files inside one folder: the workspace."""
import os


class Workspace:
    def __init__(self, root):
        self.root = os.path.realpath(root)     # the one folder the tools may use

    def path(self, relative):
        """Turn a path from the model into a real path; refuse anything outside root."""
        full = os.path.realpath(os.path.join(self.root, relative))
        if os.path.commonpath([self.root, full]) != self.root:
            raise ValueError(f"{relative} is outside the workspace")
        return full

    def read_file(self, path):
        full = self.path(path)
        if not os.path.isfile(full):           # our own words: no real paths leak out
            raise ValueError(f"there is no file called {path}")
        with open(full, encoding="utf-8") as f:
            return f.read()

    def list_dir(self, path):
        folder = self.path(path)
        if not os.path.isdir(folder):
            raise ValueError(f"there is no folder called {path}")
        names = []
        for name in sorted(os.listdir(folder)):
            if os.path.isdir(os.path.join(folder, name)):
                name = name + "/"              # folders end with a slash
            names.append(name)
        return "\n".join(names)

    def write_file(self, path, content):
        """NAIVE on purpose: replaces the WHOLE file. Level 3 replaces this tool."""
        with open(self.path(path), "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} characters to {path}"
