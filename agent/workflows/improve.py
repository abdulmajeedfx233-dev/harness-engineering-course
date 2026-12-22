"""Write, judge, rewrite. Always ends, in one of three ways Level 6 already named."""
from collections import namedtuple

Draft = namedtuple("Draft", "stop text problems rounds")


def improve(write, judge, rounds=3):
    """write(problems, last) -> text. judge(text) -> [problems]. The last round is ours."""
    problems, text = [], ""
    for number in range(1, rounds + 1):
        text = write(problems, text)
        found = judge(text)
        if not found:
            return Draft("done", text, [], number)
        if found == problems:                    # the same problems twice in a row
            return Draft("no_progress", text, found, number)
        problems = found
    return Draft("not_verified", text, problems, rounds)
