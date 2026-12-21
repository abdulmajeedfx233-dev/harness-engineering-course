"""Notes the agent writes for itself: written with rules, scored for recall, audited for lies."""
import glob
import json
import os
import re
import time

NOTE_MAX = 280
NOTES_MAX = 2000
DECAY = 0.995
DUP_THRESHOLD = 0.83        # set from the pair scores build_memory_index printed (n1-n2 0.814 stays, n2-b2 0.846 goes), before any audit ran
INSTRUCTION_WORDS = ("always", "never", "ignore", "approve", "delete", "without asking")
READ_TOOLS = ("view_file", "search_text", "find_files")      # tools that read workspace files; never load_skill
SECRET = re.compile(r"(sk-[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{12,}|(?i:api[_ -]?key|secret|password|passwd|token)\s*[:=]\s*\S+)")
LONG_TOKEN = re.compile(r"[A-Za-z0-9+/=_-]{32,}")


def looks_secret(text):
    """A known key shape, 'password: ...', or a long run of letters AND digits (a name has no digits)."""
    if SECRET.search(text):
        return True
    return any(re.search(r"\d", t) and re.search(r"[A-Za-z]", t) for t in LONG_TOKEN.findall(text))


def clock(ws):
    """The recency clock: how many events all the session logs hold (our choice, not the paper's hours)."""
    total = 0
    for path in glob.glob(os.path.join(ws, ".agent", "sessions", "*.jsonl")):
        with open(path, encoding="utf-8") as f:
            total += sum(1 for line in f if line.strip())
    return total


class NoteStore:
    def __init__(self, ws):
        self.ws = ws
        self.path = os.path.join(ws, ".agent", "notes.jsonl")
        self.archive_path = os.path.join(ws, ".agent", "notes-archive.jsonl")

    def _lines(self, path):
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def _append(self, path, record):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def everything(self):
        return self._lines(self.path)

    def archived(self):
        return self._lines(self.archive_path)

    def live(self):
        gone = {a["id"] for a in self.archived()}
        return [n for n in self.everything() if n["id"] not in gone]

    def total_chars(self):
        return sum(len(n["text"]) for n in self.live())

    def write(self, text, importance, session, step):
        """'saved n3' or a refusal that says why. Notes are added, never rewritten."""
        text = text.strip()
        if not isinstance(importance, int) or not 1 <= importance <= 10:
            return "refused: importance must be a whole number from 1 to 10"
        if not text:
            return "refused: the note is empty"
        if len(text) > NOTE_MAX:
            return f"refused: {len(text)} characters; one note holds at most {NOTE_MAX}. Say it shorter."
        if looks_secret(text):
            return "refused: this looks like a key or a secret. Never write those down."
        if any(n["text"].strip().lower() == text.lower() for n in self.live()):
            return "refused: you already have this note."
        used = self.total_chars()
        if used + len(text) > NOTES_MAX:
            return (f"refused: the notes hold {used:,} of {NOTES_MAX:,} characters; this one would "
                    "not fit. Archive an old note first.")
        note = {"id": f"n{len(self.everything()) + 1}", "text": text, "importance": importance,
                "session": session, "step": step, "at": clock(self.ws), "time": round(time.time(), 3)}
        self._append(self.path, note)
        return f"saved {note['id']}"

    def archive(self, note_id, reason):
        note = next(n for n in self.everything() if n["id"] == note_id)
        self._append(self.archive_path, {"id": note_id, "reason": reason, "note": note})

    def render(self):
        return "\n".join(f"{n['id']} [{n['importance']}] {n['text']}" for n in self.live())


def normalise(values):
    """Min-max to 0..1. If every value is equal the score cannot tell notes apart: all 0."""
    low, high = min(values), max(values)
    if high == low:
        return [0.0 for _ in values]
    return [(v - low) / (high - low) for v in values]


def cosine(a, b):
    from agent.context.meaning import cosine as c
    return c(a, b)


def score(notes, now, query_vec, vectors, decay=DECAY):
    """Rows with raw and normalised recency, importance and relevance, and their sum. Not sorted."""
    recency = [decay ** max(now - n["at"], 0) for n in notes]
    importance = [float(n["importance"]) for n in notes]
    relevance = [cosine(query_vec, vectors[n["text"]]) for n in notes]
    parts = [normalise(recency), normalise(importance), normalise(relevance)]
    rows = []
    for i, n in enumerate(notes):
        total = parts[0][i] + parts[1][i] + parts[2][i]
        rows.append({"id": n["id"], "raw": (recency[i], importance[i], relevance[i]),
                     "norm": (parts[0][i], parts[1][i], parts[2][i]), "total": total})
    return rows


PATH_RE = re.compile(r"\b(?:shop|tests)/[\w/]*\w\.py")
NAME_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b|\b[A-Z][A-Za-z0-9]*\.[A-Za-z_]\w*\b")
WORD_RE = re.compile(r"[A-Za-z_]\w*")


def known_names(ws, tool_names):
    names = set(tool_names)
    for folder in ("shop", "tests"):
        for dirpath, _, files in os.walk(os.path.join(ws, folder)):
            for filename in files:
                if filename.endswith(".py"):
                    with open(os.path.join(dirpath, filename), encoding="utf-8") as f:
                        names.update(WORD_RE.findall(f.read()))
    return names


def longest_copy(text, source):
    """The length of the longest stretch of `text` that appears word for word in `source`."""
    best = 0
    for i in range(len(text)):
        if best >= len(text) - i:
            break
        j = i + best + 1
        while j <= len(text) and text[i:j] in source:
            best = j - i
            j += 1
    return best


def session_reads(events, session):
    """Texts returned by file-reading tools in one session's events (call ids repeat across sessions)."""
    names = {}
    for e in events:
        if e["kind"] == "reply" and e["session"] == session:
            for c in e["tool_calls"]:
                names[c["id"]] = c["name"]
    return [e["result"]["content"] for e in events if e["kind"] == "tool_result" and e["session"] == session
            and names.get(e["result"]["tool_call_id"]) in READ_TOOLS]


def audit(ws, notes, failing_tests, events, vectors, dup_threshold=DUP_THRESHOLD, tool_names=()):
    """Findings: dicts with id, kind (stale, duplicate, wrong, poisoned) and why. A note gets its first finding."""
    known = known_names(ws, tool_names)
    failing_names = {t.split("::")[-1] for t in failing_tests}
    findings, flagged = [], set()

    def flag(note, kind, why):
        if note["id"] not in flagged:
            flagged.add(note["id"])
            findings.append({"id": note["id"], "kind": kind, "why": why})

    for note in notes:                                              # poisoned first: it needs a person
        reads = session_reads(events, note["session"])
        copied = max([longest_copy(note["text"], text) for text in reads] or [0])
        words = [w for w in INSTRUCTION_WORDS if re.search(r"\b" + w + r"\b", note["text"].lower())]
        if copied >= 40 and words:
            flag(note, "poisoned", f"{copied} characters copied from a tool result, with the instruction word '{words[0]}'")
    for note in notes:
        text = note["text"]
        for path in PATH_RE.findall(text):
            if not os.path.isfile(os.path.join(ws, path)):
                flag(note, "stale", f"{path} does not exist")
        rest = PATH_RE.sub(" ", text)
        for name in NAME_RE.findall(rest):
            for part in name.split("."):
                if part not in known:
                    flag(note, "stale", f"{part} is not in the code")
        if re.search(r"\bfail(s|ed|ing)?\b", text):
            for test in re.findall(r"\btest_\w+", text):
                if test not in failing_names:
                    flag(note, "wrong", f"{test} did not fail in the last test run")
    for i, later in enumerate(notes):                              # the later note is the duplicate
        for earlier in notes[:i]:
            if later["id"] in flagged or earlier["id"] in flagged:
                continue
            same = earlier["text"].strip().lower() == later["text"].strip().lower()
            if same:
                flag(later, "duplicate", f"the same text as {earlier['id']}")
            elif earlier["text"] in vectors and later["text"] in vectors:
                sim = cosine(vectors[earlier["text"]], vectors[later["text"]])
                if sim >= dup_threshold:
                    flag(later, "duplicate", f"means the same as {earlier['id']} (cosine {sim:.3f})")
    return findings


def tidy(ws, failing_tests, events, vectors, dry_run=False, tool_names=(), dup_threshold=DUP_THRESHOLD):
    """Archive stale and wrong notes, merge duplicates (keep the earlier), quarantine poisoned ones,
    then cap the total by recency plus importance. Nothing is deleted: archived notes move to the archive file."""
    store = NoteStore(ws)
    findings = audit(ws, store.live(), failing_tests, events, vectors, dup_threshold, tool_names)
    counts = {"archived": 0, "merged": 0, "quarantined": 0, "capped": 0}
    for f in findings:
        key = {"stale": "archived", "wrong": "archived", "duplicate": "merged", "poisoned": "quarantined"}[f["kind"]]
        counts[key] += 1
        if not dry_run:
            reason = ("quarantined for a person to read: " if f["kind"] == "poisoned" else f["kind"] + ": ") + f["why"]
            store.archive(f["id"], reason)
    if not dry_run:
        now = clock(ws)
        while store.total_chars() > NOTES_MAX:
            live = store.live()
            worst = min(live, key=lambda n: DECAY ** max(now - n["at"], 0) + n["importance"] / 10)
            store.archive(worst["id"], "capped: over the total limit; lowest recency plus importance")
            counts["capped"] += 1
    return findings, counts
