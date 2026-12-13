"""One command to check the Level 1 repo state.

Expected: agent tests pass, example tests pass, every example runs, and the
shop suite has exactly ONE failure: the seeded refund rounding bug that the
agent will fix in Level 2.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def run(cmd):
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return result.returncode, (result.stdout + result.stderr).strip().splitlines()


def main() -> int:
    ok = True
    for target in ("tests/agent", "tests/examples"):
        code, lines = run(PY + [target])
        print(f"{target:<12} {lines[-1]}")
        ok &= code == 0
    code, lines = run(PY + ["tests/shop"])
    print(f"{'tests/shop':<12} {lines[-1]}  (expected: 1 failed, 5 passed)")
    ok &= lines[-1].startswith("1 failed, 5 passed")
    for name in ("toy_tokenizer", "sampling", "two_calls", "pretend_loop", "cliffhanger"):
        code, lines = run([sys.executable, "-m", f"examples.{name}"])
        print(f"examples.{name:<14} exit {code}")
        ok &= code == 0
    # Drive the chat once with typed lines, then read its log (arc 10 drill one).
    with tempfile.TemporaryDirectory() as tmp:
        log = str(Path(tmp) / "chat.jsonl")
        chat = subprocess.run([sys.executable, "-m", "agent.chat", "--transcript", log],
                              cwd=ROOT, input="My name is Sam.\nWhat is my name?\nquit\n",
                              capture_output=True, text=True)
        code, lines = run([sys.executable, "-m", "examples.read_log", log])
        print(f"agent.chat + read_log   exit {chat.returncode}/{code}: {lines[-1]}")
        ok &= chat.returncode == 0 and code == 0 and lines[-1].startswith("4 messages")
    print("LEVEL 1 CHECKS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
