"""Level 7: running pieces together, counting votes, and write-judge-rewrite loops."""
import time

from agent.workflows.improve import improve
from agent.workflows.parallel import run_all, vote


def test_answers_keep_the_order_asked_even_when_the_first_job_is_the_slowest():
    def slow():
        time.sleep(0.2)
        return 0
    jobs = [slow] + [lambda n=n: n for n in range(1, 8)]
    assert [done.value for done in run_all(jobs, workers=4)] == list(range(8))


def test_one_failed_job_leaves_a_marked_gap_and_seven_answers():
    def broken():
        raise RuntimeError("the model did not answer")
    jobs = [lambda n=n: n for n in range(8)]
    jobs[2] = broken
    done = run_all(jobs, workers=4)
    assert [d.ok for d in done].count(True) == 7 and not done[2].ok
    assert done[2].value == "RuntimeError: the model did not answer"


def test_a_vote_needs_enough_votes_to_win():
    assert vote(["catalog", "orders", "orders"], need=2) == ("orders", 2)
    assert vote(["orders"] * 3, need=2) == ("orders", 3)


def test_with_no_majority_nobody_wins():
    assert vote(["catalog", "orders", "pricing"], need=2) == (None, 1)
    assert vote(["a", "a", "b", "b"], need=2) == (None, 2)         # a tie is not a win


def writer(texts):
    """A writer that gives the next prepared draft each time it is asked."""
    drafts = iter(texts)
    return lambda problems, last: next(drafts)


def test_the_judge_finds_nothing_in_round_three_and_the_loop_is_done():
    lists = iter([["a", "b"], ["a"], []])
    got = improve(writer(["d1", "d2", "d3"]), lambda text: next(lists), rounds=3)
    assert (got.stop, got.rounds, got.text, got.problems) == ("done", 3, "d3", [])


def test_the_same_problems_twice_in_a_row_is_no_progress():
    got = improve(writer(["d1", "d1", "d1"]), lambda text: ["too long"], rounds=3)
    assert (got.stop, got.rounds) == ("no_progress", 2)


def test_rounds_used_up_with_a_problem_left_is_not_verified_and_lists_it():
    lists = iter([["a", "b", "c"], ["b", "c"], ["c"]])
    got = improve(writer(["d1", "d2", "d3"]), lambda text: next(lists), rounds=3)
    assert (got.stop, got.rounds, got.problems) == ("not_verified", 3, ["c"])
