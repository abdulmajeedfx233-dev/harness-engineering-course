"""A scratch copy of the shop with its own pyproject.toml: the real shop is never touched."""
import os
import shutil
import subprocess
import sys

from examples._frozen import HERE, frozen

PYPROJECT = '[tool.pytest.ini_options]\npythonpath = ["."]\ntestpaths = ["tests"]\n'


def fresh(name):
    """A new folder runs/v08-<name> with shop/ and tests/shop/ from the frozen copy."""
    folder = os.path.join(HERE, "runs", "v08-" + name)
    shutil.rmtree(folder, ignore_errors=True)          # our own folder from an earlier run
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(os.path.join(frozen(), "shop"), os.path.join(folder, "shop"), ignore=skip)
    shutil.copytree(os.path.join(frozen(), "tests", "shop"),
                    os.path.join(folder, "tests", "shop"), ignore=skip)
    with open(os.path.join(folder, "pyproject.toml"), "w", encoding="utf-8") as f:
        f.write(PYPROJECT)
    return folder


def pytest(folder, *words):
    """(last line, [failing lines]) of a quiet pytest run inside the scratch copy."""
    command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    done = subprocess.run(command + (list(words) or ["tests/shop"]), cwd=folder,
                          capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL)
    lines = done.stdout.strip().split("\n")
    return lines[-1], [x for x in lines if x.startswith(("E ", "FAILED"))]


def python(folder, code):
    """Run a few lines of Python inside the scratch copy, and return what they print."""
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=folder,
                          capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL)
    return done.stdout.strip() + done.stderr.strip()
