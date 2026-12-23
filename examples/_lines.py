"""Helpers for the Level 9 demos: show a long message line on a screen that is 95 wide."""
import textwrap

WIDTH = 88


def pieces(line):
    """Cut a line at spaces where it can, so that the pieces add up to the line."""
    return textwrap.wrap(line, WIDTH, drop_whitespace=False, break_on_hyphens=False) or [""]


def show(arrow, line, note=""):
    """Print a message line in pieces. On the wire it is still ONE line."""
    parts = pieces(line)
    shown = f", shown in {len(parts)} pieces:" if len(parts) > 1 else ":"
    named = f" ({note})" if note else ""
    print(f"{arrow} one line, {len(line):,} characters{named}{shown}")
    for part in parts:
        print("   " + part)


def indent(text, margin="   "):
    """Print a long text with a margin, cut at spaces."""
    for row in text.split("\n"):
        for part in pieces(row):
            print(margin + part)
