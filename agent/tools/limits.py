"""Keep long text short, and always say what was left out."""

MAX_OUTPUT = 2000    # characters of command output we pass on


def head_and_tail(text, limit=MAX_OUTPUT):
    """Keep the start and the end: the end is often where the answer is."""
    if len(text) <= limit:
        return text
    half = limit // 2
    hidden = len(text) - 2 * half
    return (text[:half] + f"\n[... {hidden} characters cut from the middle ...]\n"
            + text[-half:])


def numbered(lines, first):
    """Put a line number in front of each line: '22 | def line_for(...)'."""
    out = []
    for number, line in enumerate(lines, start=first):
        out.append(f"{number} | {line}")
    return "\n".join(out)
