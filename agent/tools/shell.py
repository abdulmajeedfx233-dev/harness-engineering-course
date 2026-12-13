"""run_tests: our first sensor. It runs the shop's tests and reports back."""
import subprocess
import sys

TEST_COMMAND = [sys.executable, "-B", "-I", "-m", "pytest", "-q",
                "-p", "no:cacheprovider", "tests/shop"]


class Shell:
    def __init__(self, root, timeout=120):
        self.root = root           # run commands inside the workspace
        self.timeout = timeout     # seconds before we give up

    def run_tests(self):
        """Always the same fixed command: the model cannot choose what runs."""
        try:
            done = subprocess.run(TEST_COMMAND, cwd=self.root, capture_output=True,
                                  text=True, timeout=self.timeout)
        except subprocess.TimeoutExpired:
            return f"the tests did not finish within {self.timeout} seconds"
        lines = done.stdout.strip().splitlines()
        if not lines:
            return "pytest printed nothing; exit code " + str(done.returncode)
        summary = lines[-1].split(" in ")[0]   # "1 failed, 5 passed in 0.1s" -> keep the counts
        report = [summary]
        for line in lines:
            if line.startswith("FAILED") or line.startswith("ERROR"):
                report.append(line)            # which test failed, and why
        return "\n".join(report)
