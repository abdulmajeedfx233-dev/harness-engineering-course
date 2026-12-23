"""Check a team's reports against the files and the key. Look at the result, not the steps."""
import re
from collections import namedtuple

Checked = namedtuple("Checked", "reported confirmed invented missing never_opened dead")


def spot(text):
    """'shop/refunds.py:18 wrong, why' -> 'shop/refunds.py:18'."""
    return text.split(" ")[0]


def check(reports, key):
    """reports: every worker so far. key: {'path:line'} from plain code.

    confirmed: reported and in the key. invented: reported, but nothing rounds there.
    missing: in the key, nobody reported it. never_opened: files a brief named that no worker
    viewed. dead: one line for each worker that did not finish, never read as 'nothing'."""
    reported = {spot(p) for r in reports for p in r.places}
    named = {f.split(":")[0] for r in reports for f in r.brief.files}
    viewed = {path for r in reports for path, _ in r.opened}
    dead = [f"worker {n}: {r.stop} ({r.why}); files: {', '.join(r.brief.files)}"
            for n, r in enumerate(reports, 1) if r.stop != "done"]
    return Checked(sorted(reported), sorted(reported & key), sorted(reported - key),
                   sorted(key - reported), sorted(named - viewed), dead)


def line_text(root, spot_text, read):
    """The text of the reported line, so a person sees what the worker took for rounding."""
    path, _, number = spot_text.rpartition(":")
    lines = read(root, path).split("\n")
    return lines[int(number) - 1].strip() if re.fullmatch(r"\d+", number) else ""
