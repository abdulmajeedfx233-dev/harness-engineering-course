"""Plain code first: read every Python file as a tree, and list each place that rounds."""
import ast
import time
from collections import Counter

from examples._frozen import frozen, python_files, read

NAMES = {"round", "quantize", "ceil", "floor"}      # calls that round
SLASHES = "/" + "/"                                  # the text of floor division


def is_floor(node):
    return isinstance(node.op, ast.FloorDiv)


def places(root):
    """[(path, line, what)] for every rounding call and every floor division, by the tree."""
    rows = set()
    for path in python_files(root):
        for node in ast.walk(ast.parse(read(root, path))):
            if isinstance(node, ast.Call):           # a call, such as x.quantize(...)
                name = getattr(node.func, "id", getattr(node.func, "attr", ""))
                if name in NAMES:
                    rows.add((path, node.lineno, name))
            elif isinstance(node, (ast.BinOp, ast.AugAssign)) and is_floor(node):
                rows.add((path, node.lineno, SLASHES))
    return sorted(rows, key=lambda row: (not row[0].startswith("shop/"), row))


if __name__ == "__main__":
    root = frozen()
    places(root)                                     # first run: warms the disk
    began = time.perf_counter()
    files, found = python_files(root), places(root)
    seconds = time.perf_counter() - began
    size = {path: len(read(root, path)) for path in files}
    where = list(dict.fromkeys(path for path, _, _ in found))
    print(f"repository: {len(files)} Python files, {sum(size.values()):,} characters")
    kinds = Counter(what for _, _, what in found)
    print(f"{len(found)} places in {len(where)} files: "
          + ", ".join(f"{count} {what}" for what, count in kinds.most_common()))
    print(f"the {len(where)} files hold {sum(size[p] for p in where):,} characters; "
          f"{len(files) - len(where)} files have no rounding at all")
    print(f"time: {seconds:.1f} seconds (second run, disk warm)")
    lines = [line for p in files for line in read(root, p).split("\n")]
    print(f"a plain text search finds the word 'round' on {sum('round' in x for x in lines)} "
          f"lines and two slashes on {sum(SLASHES in x for x in lines)} lines, "
          "web addresses and comments among them")
    print()
    for path in where:
        print(f"{path:42} {size[path]:6,} chars  "
              + " ".join(f"{n}:{what}" for p, n, what in found if p == path))
