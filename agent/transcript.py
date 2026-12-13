"""An append-only log: one JSON object per line, never rewritten."""
import json
import os
import time


class Transcript:
    def __init__(self, path):
        self.path = path
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)   # create the folder if it's missing

    def log(self, kind, data):
        record = {"time": round(time.time(), 3), "kind": kind}
        record.update(data)                      # add the fields we were given
        with open(self.path, "a", encoding="utf-8") as f:   # "a" means append
            f.write(json.dumps(record) + "\n")

    def read(self):
        records = []
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        return records
