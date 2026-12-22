"""Write, judge, rewrite. The judge is code. The three writers are prepared drafts."""
from agent.demo_workflows import writer
from agent.workflows.improve import improve
from agent.workflows.step import ask_once
from examples._saved import tickets

TICKET = tickets()["T-02"]
NEXT = ("we will", "you will", "next", "within")
PROMISES = ("will refund", "full refund", "refund of", "$")


def judge(text):
    """Three rules. Each broken rule is one line of feedback."""
    problems, lower = [], text.lower()
    if len(text.split()) > 40:
        problems.append(f"too long: {len(text.split())} words, at most 40")
    if not any(words in lower for words in NEXT):
        problems.append("does not say what happens next")
    promised = [words for words in PROMISES if words in lower]
    if promised:
        problems.append(f"promises money: '{promised[0]}'")
    return problems


TITLES = {"listens": "one that listens", "ignores": "one that does not listen",
          "slow": "one that listens but is slow"}
for name in TITLES:
    model = writer(name)

    def write(problems, last):
        asked = "Write a short reply to this ticket.\n\n" + TICKET
        if problems:
            asked += "\n\nProblems with your last draft:\n" + "\n".join(problems)
        text = ask_once(model, asked)
        print(f"  draft {len(model.calls)}: {text}")
        for line in judge(text):
            print("    problem: " + line)
        return text

    print(f"\nthe writer: {TITLES[name]} (prepared drafts)")
    result = improve(write, judge, rounds=3)
    left = f"; still wrong: {result.problems}" if result.problems else ""
    print(f"  ended {result.stop} after {result.rounds} rounds, "
          f"{len(model.calls)} calls (calls = drafts){left}")
