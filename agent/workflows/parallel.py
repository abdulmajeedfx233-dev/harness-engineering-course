"""Run independent pieces at the same time, and count votes."""
from collections import Counter, namedtuple
from concurrent.futures import ThreadPoolExecutor

Done = namedtuple("Done", "ok value")        # value: the answer, or what went wrong


def run_all(jobs, workers=4):
    """jobs: functions with no inputs. Answers keep the order asked. A failure is a gap."""
    def attempt(job):
        try:
            return Done(True, job())
        except Exception as err:                  # one failed piece must not end the night
            return Done(False, f"{type(err).__name__}: {err}")
    with ThreadPoolExecutor(max_workers=workers) as pool:    # pool.map keeps the order
        return list(pool.map(attempt, jobs))


def vote(answers, need):
    """(winner, count): the one answer with `need` votes or more. No majority: (None, best)."""
    ranked = Counter(answers).most_common(2) or [(None, 0)]
    best, count = ranked[0]
    alone = len(ranked) == 1 or ranked[1][1] < count
    return (best, count) if count >= need and alone else (None, count)
