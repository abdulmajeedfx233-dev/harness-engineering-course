"""The audited repository: a frozen copy of tag video-07, so the new files of Level 8 never
change a count between two runs. Made with git archive into a temporary folder."""
import io
import os
import subprocess
import tarfile
import tempfile

TAG = "video-07"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # example-shop
SKIP = {"runs", "__pycache__", ".git", ".pytest_cache"}                  # as Video 7's audit


def frozen():
    """The folder of the frozen copy. V08_FROZEN names one that is made already."""
    named = os.environ.get("V08_FROZEN")
    if named:
        return named
    def git(*words):
        done = subprocess.run(["git", *words], cwd=HERE, capture_output=True, check=True)
        return done.stdout

    commit = git("rev-parse", TAG + "^{commit}").decode().strip()
    folder = os.path.join(tempfile.gettempdir(), "v08_frozen_" + commit[:10])
    if not os.path.exists(folder + ".ready"):                     # made once, then reused
        archive = io.BytesIO(git("archive", "--format=tar", TAG))
        tarfile.open(fileobj=archive).extractall(folder)
        with open(folder + ".ready", "w", encoding="utf-8") as f:
            f.write(f"git archive of tag {TAG}, commit {commit}\n")
    os.environ["V08_FROZEN"] = folder        # a program that starts others passes it on
    return folder


def python_files(root):
    """Every .py file under root: the shop first, then A to Z. No runs/, no caches."""
    found = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        found += [os.path.relpath(os.path.join(folder, n), root).replace(os.sep, "/")
                  for n in names if n.endswith(".py")]
    return sorted(found, key=lambda path: (not path.startswith("shop/"), path))


def read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return f.read()
