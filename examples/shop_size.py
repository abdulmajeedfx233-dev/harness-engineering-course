"""Arc 3: how much of the model's desk would our own shop fill? (rough rule: characters / 3)"""
import subprocess
import sys
from pathlib import Path

from agent.budget import estimate_tokens

ROOT = Path(__file__).resolve().parent.parent


def show(label, characters):
    print(f"{label:<22}{characters:>6} characters -> {estimate_tokens('x' * characters):>5} tokens")


refunds = (ROOT / "shop" / "refunds.py").read_text(encoding="utf-8")
show("shop/refunds.py", len(refunds))

shop_chars = 0
files = 0
for path in sorted((ROOT / "shop").glob("*.py")):
    shop_chars = shop_chars + len(path.read_text(encoding="utf-8"))
    files = files + 1
show(f"shop/ ({files} files)", shop_chars)

done = subprocess.run([sys.executable, "-B", "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/shop"],
                      cwd=ROOT, capture_output=True, text=True)
test_chars = len(done.stdout)
show("one test run's output", test_chars)

total = estimate_tokens("x" * shop_chars) + estimate_tokens("x" * test_chars)
print(f"{'files + test output':<22}{'':>6}            -> {total:>5} tokens")
