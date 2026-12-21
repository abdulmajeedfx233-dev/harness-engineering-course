"""What does Level 4's log hold? Count the records, the characters, the copies, the runs."""
import json
import sys

path = sys.argv[1]
records, chars, copied, runs, kinds, request_chars = 0, 0, 0, 0, {}, 0
previous = None
with open(path, encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        record = json.loads(line)
        records += 1
        chars += len(line.rstrip("\n"))
        kinds[record["kind"]] = kinds.get(record["kind"], 0) + 1
        if record["kind"] == "request":
            request_chars += len(line.rstrip("\n"))
            if record["step"] == 1:
                runs += 1
                previous = None
            if previous is not None:      # a message the request before this one already held is a copy
                copied += sum(len(json.dumps(m)) for m, old in zip(record["messages"], previous) if m == old)
            previous = record["messages"]
print(f"records: {records}")
print(f"characters in the file: {chars:,}")
print(f"characters in request records, each a copy of the whole history so far: {request_chars:,} ({100 * request_chars // chars} of every 100)")
print(f"of those, characters the request before already held, word for word: {copied:,}")
print(f"runs in this file (requests numbered step 1): {runs}")
print("kinds:", ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
markers = [k for k in kinds if k in ("start", "end", "session")]
print("lines that say which run it is or whether it finished:", ", ".join(markers) if markers else "none")
