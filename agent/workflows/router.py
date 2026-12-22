"""A router: the model names a label; your code decides what that label may start."""


def route(answer, paths, fallback):
    """(name, function). No usable answer, or a label with no path, takes the fallback."""
    label = answer.data.get("label") if answer.ok else None
    if label in paths:
        return label, paths[label]
    return "fallback", fallback
