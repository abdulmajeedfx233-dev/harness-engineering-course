"""List every function in shop/ that has no help text."""
import ast
from pathlib import Path

for file in sorted(Path("shop").glob("*.py")):
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef) and not ast.get_docstring(node):
            print(file.as_posix(), node.name)
