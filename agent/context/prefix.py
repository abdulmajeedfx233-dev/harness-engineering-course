"""The shared start of two requests, and the cache arithmetic (arithmetic, not a bill)."""
import json

# Published figures, read live on 21 Dec 2026. None means "not read": demos then print
# "not yet checked" instead of a number. The fact-check step re-reads these pages.
PRICES = {
    "date_read": "21 Dec 2026",
    "source": "https://platform.claude.com/docs/en/build-with-claude/prompt-caching",
    "write_5m": 1.25,       # cache write, 5-minute lifetime, times the normal input price
    "write_1h": 2.0,        # cache write, 1-hour lifetime
    "read": 0.1,            # cache read (the page notes per-model exceptions)
    "lifetime_minutes": 5,  # refreshed each time the cached start is used
    # smallest cacheable prompt, in tokens, by model class (the page lists it per model)
    "minimum_tokens": {"Sonnet 4.6 / Sonnet 5": 1024, "Opus 4.7": 2048, "Haiku 4.5 / Opus 4.5": 4096,
                       "Sonnet 5.5 / Opus 5 / Haiku 5.5": 512},
    "demo_minimum_tokens": 1024,
    "chars_per_token": 3,   # Video 1's rule: divide characters by three (a rough guess: high on older models, low on newer ones)
    "openai_source": "https://developers.openai.com/api/docs/guides/prompt-caching",
    "openai_note": "automatic; 1,024 tokens minimum on GPT-5.6 and later; field "
                   "usage.input_tokens_details.cached_tokens; cache reads 0.1x on GPT-5.6 and later",
}


def minimum_chars():
    """The demo's minimum cacheable length in characters, by Video 1's rule (None if unread)."""
    tokens = PRICES["demo_minimum_tokens"]
    if tokens is None:
        return None
    return tokens * PRICES["chars_per_token"]


def parts(request, tools):
    """The request as the provider orders it: tools, then system, then messages."""
    out = [("[tool]", json.dumps(tool)) for tool in tools]
    for message in request:
        if message["role"] == "system":
            out.append(("[system]", message["content"]))
    for message in request:
        if message["role"] == "system":
            continue
        text = message["content"]
        for call in message.get("tool_calls", []):
            text += json.dumps(call["args"])
        label = "[result]" if message["role"] == "tool" else "[" + message["role"] + "]"
        out.append((label, text))
    return out


def layout(request, tools):
    """One long string: every part behind a short label. Its length is the ledger total
    plus the labels (label_count says how many parts there are)."""
    return "".join(label + " " + text + "\n" for label, text in parts(request, tools))


def label_count(request, tools):
    return len(parts(request, tools))


def shared_start(a, b):
    """How many characters at the start are identical."""
    count = 0
    for x, y in zip(a, b):      # zip walks both strings together, stopping at the shorter
        if x != y:
            break
        count += 1
    return count


def fresh(previous, current):
    """Characters in this request that the previous one did not already start with."""
    return len(current) - shared_start(previous, current)


def request_rows(layouts):
    """(length, shared with the one before) for each request in a run."""
    rows, previous = [], ""
    for text in layouts:
        rows.append((len(text), shared_start(previous, text)))
        previous = text
    return rows


def cache_units(rows, write, read, minimum_chars):
    """Units for a run, plain and with a cache. rows are (length, shared) pairs.
    A prompt under the minimum is not cached: it costs 1 per character.
    Otherwise the shared start costs `read`, and the fresh rest costs `write`.
    A shared start under the minimum counts as no shared start. Returns (plain, cached)."""
    if write is None or read is None or minimum_chars is None:
        return None
    plain = sum(length for length, _ in rows)
    cached = 0.0
    for length, shared in rows:
        if length < minimum_chars:
            cached += length
            continue
        if shared < minimum_chars:
            shared = 0
        cached += (length - shared) * write + shared * read
    return plain, round(cached)
