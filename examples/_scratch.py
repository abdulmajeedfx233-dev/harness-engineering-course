"""A scratch copy of the Level 6 base workspace, so an example never touches the real one."""
import atexit
import os
import shutil
import sys

BASE = os.environ.get("V06_BASE", "runs/v06-base")     # Video 5's state: 1 failed, 6 passed, next F2
folders = []


def force(func, path, _):
    os.chmod(path, 0o700)           # git's own files are read-only on Windows
    func(path)


def clean_up():
    for folder in folders:
        shutil.rmtree(folder, onerror=force, ignore_errors=False) if os.path.exists(folder) else None


atexit.register(clean_up)


def copy(base=None):
    """A fresh copy of the base workspace. Gone when the program ends."""
    folder = os.path.abspath(os.path.join("runs", "v06-scratch"))   # inside the project: no user folder shows
    if os.path.exists(folder):
        shutil.rmtree(folder, onerror=force)
    folders.append(folder)
    shutil.copytree(base or BASE, folder)
    return folder


def run_text(words, cwd):
    """Run a program, return everything it printed."""
    import subprocess
    done = subprocess.run([sys.executable, *words], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return done.stdout + done.stderr
