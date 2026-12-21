"""Save points: a git commit after each verified step, in the workspace's OWN repository only."""
import os
import subprocess
import sys

BRANCH = "agent/work"
GITIGNORE = ".agent/\nruns/\n__pycache__/\n.pytest_cache/\n"
TEST_ARGS = ["-I", "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider", "tests/shop"]


class NotOwnRepo(Exception):
    """git would act on a repository that is not the workspace's own."""


def _run(words, cwd):
    done = subprocess.run(words, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def top_folder(ws):
    """The folder git thinks the repository starts in (git walks UP the folders), or None."""
    code, out, _ = _run(["git", "rev-parse", "--show-toplevel"], ws)
    return out if code == 0 and out else None


def own_repo(ws):
    """True only if the repository's top folder is the workspace itself."""
    top = top_folder(ws)
    if top is None:
        return False
    same = lambda p: os.path.normcase(os.path.realpath(p))  # noqa: E731
    return same(top) == same(ws)


def git(ws, *args):
    """Run one git command in the workspace, but only in the workspace's own repository."""
    ws = os.path.abspath(ws)
    if args[0] != "init" and not own_repo(ws):
        raise NotOwnRepo(f"{ws} is not the top folder of a repository of its own; git was not run")
    code, out, err = _run(["git", *args], os.path.abspath(ws))
    if code != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {err or out}")
    return out


def test_state(ws):
    """(summary, failing): the shop's tests run now, e.g. ("1 failed, 5 passed", {"tests/shop/..::name"})."""
    code, out, err = _run([sys.executable, *TEST_ARGS], ws)
    lines = out.splitlines()
    failing = set()
    for line in lines:
        if line.startswith(("FAILED", "ERROR")):
            failing.add(line.split(" ", 1)[1].split(" - ")[0].strip())
    summary = lines[-1].split(" in ")[0] if lines else "pytest printed nothing"
    return summary, failing


def init_repo(ws, branch=BRANCH):
    """Make the workspace a repository of its own, with a baseline commit on its own branch."""
    with open(os.path.join(ws, ".gitignore"), "w", encoding="utf-8", newline="\n") as f:
        f.write(GITIGNORE)
    git(ws, "init", "-q", "-b", branch)
    for key, value in (("user.name", "example-shop agent"), ("user.email", "agent@example.com"),
                       ("core.autocrlf", "false"), ("core.safecrlf", "false"), ("commit.gpgsign", "false")):
        git(ws, "config", key, value)
    summary, failing = test_state(ws)
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", f"baseline: {summary}")
    return summary, failing


def short(ws):
    return git(ws, "rev-parse", "--short", "HEAD")


def checkpoint(ws, session, step, what, baseline, feature=None):
    """After a step: None if nothing changed; a checkpoint event if the tests are no worse than the
    baseline; a checkpoint_refused event (nothing committed) if a test fails that did not before."""
    if not git(ws, "status", "--porcelain"):
        return None
    summary, failing = test_state(ws)
    base_summary, base_failing = baseline
    new = sorted(failing - base_failing)
    if new:
        return {"kind": "checkpoint_refused", "step": step, "what": what, "tests": summary,
                "new_failures": new}
    message = f"{session} step {step}: {what}\n\ntests: {summary} (baseline: {base_summary})"
    if feature:
        message += f"\nfeature: {feature}"
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", message)
    return {"kind": "checkpoint", "step": step, "what": what, "tests": summary, "commit": short(ws)}


def revert(ws):
    """Back to the last checkpoint: reset --hard, then remove files git does not know. Ignored folders
    (.agent/, runs/) stay, because git clean without -x leaves them alone."""
    git(ws, "reset", "-q", "--hard")
    git(ws, "clean", "-q", "-fd")
    return short(ws)


def last_commits(ws, n=3):
    return git(ws, "log", f"-{n}", "--format=%h %s").splitlines()
