"""Search by meaning, without the model at demo time.

The embedding model runs only in build_index.py. Everything here reads the saved JSON
in plain Python: chunks, cosine, search, and a check for chunks that went stale."""
import ast
import hashlib
import json
import math
import os

MODEL_NAME = "all-MiniLM-L6-v2"


def chunks(root, folders):
    """One chunk per function and class, in the order ast.walk finds them: path:line, name, text.
    A class chunk is only its first four lines; its methods are chunks of their own."""
    found = []
    for folder in folders:
        base = os.path.join(root, folder)
        for dirpath, _, files in sorted(os.walk(base)):
            for filename in sorted(files):
                if not filename.endswith(".py"):
                    continue
                path = os.path.join(dirpath, filename)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                with open(path, encoding="utf-8") as f:
                    source = f.read()
                lines = source.splitlines()
                tree = ast.parse(source)
                parent = {}
                for node in ast.walk(tree):
                    for child in ast.iter_child_nodes(node):
                        parent[child] = node
                for node in ast.walk(tree):
                    if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                        continue
                    name, up = node.name, parent.get(node)
                    while isinstance(up, ast.ClassDef):
                        name, up = up.name + "." + name, parent.get(up)
                    if isinstance(node, ast.ClassDef):
                        text = "\n".join(lines[node.lineno - 1:node.lineno + 3])
                    else:
                        text = "\n".join(lines[node.lineno - 1:node.end_lineno])
                    found.append({"where": f"{rel}:{node.lineno}", "name": name, "text": text})
    return found


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def cosine(a, b):
    """Dot product divided by the two lengths."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def save_index(path, chunk_list, vectors, queries, extra):
    """queries maps a query text to its vector. Vectors are rounded to 6 places."""
    index = dict(extra)
    index["chunks"] = [dict(c, hash=text_hash(c["text"]), vector=[round(x, 6) for x in v])
                       for c, v in zip(chunk_list, vectors)]
    index["queries"] = {q: [round(x, 6) for x in v] for q, v in queries.items()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f)


def load_index(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def search(index, query_vector, k=3):
    """The k best chunks as (score, chunk), best first. Scores only compare within one query."""
    scored = [(cosine(query_vector, c["vector"]), c) for c in index["chunks"]]
    scored.sort(key=lambda pair: -pair[0])
    return scored[:k]


def saved_embedder(index):
    """embed(texts) that looks texts up in the saved file. A new text needs the model."""
    known = dict(index["queries"])
    for c in index["chunks"]:
        known[c["text"]] = c["vector"]

    def embed(texts):
        vectors = []
        for text in texts:
            if text not in known:
                raise KeyError(f"no saved vector for {text!r}. A new text needs the model: "
                               "run agent/context/build_index.py (system Python with onnxruntime).")
            vectors.append(known[text])
        return vectors
    return embed


def stale_chunks(index, root):
    """Chunks whose saved text no longer matches the file now (edited or gone), as path:line names."""
    folders = sorted({c["where"].split("/")[0] for c in index["chunks"]})
    now = {}
    for c in chunks(root, folders):
        now[(c["where"].split(":")[0], c["name"])] = text_hash(c["text"])
    stale = []
    for c in index["chunks"]:
        key = (c["where"].split(":")[0], c["name"])
        if now.get(key) != c["hash"]:
            stale.append(c["where"] + " " + c["name"])
    return stale


def minilm_embedder(model_dir, max_pieces=256):
    """embed(texts) with the real model: cut at 256 word pieces, mean pooling, normalise.
    onnxruntime, tokenizers and numpy are imported here, only when this is called."""
    import numpy as np
    import onnxruntime
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(os.path.join(model_dir, "tokenizer.json"))
    tokenizer.enable_truncation(max_length=max_pieces)
    tokenizer.enable_padding()
    session = onnxruntime.InferenceSession(os.path.join(model_dir, "onnx", "model.onnx"),
                                           providers=["CPUExecutionProvider"])
    wanted = [i.name for i in session.get_inputs()]

    def embed(texts):
        encoded = tokenizer.encode_batch(list(texts))
        ids = np.array([e.ids for e in encoded], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in wanted:
            feed["token_type_ids"] = np.zeros_like(ids)
        pieces = session.run(None, feed)[0]                  # one arrow per word piece
        weight = mask[..., None].astype(np.float32)
        mean = (pieces * weight).sum(1) / weight.sum(1)      # mean pooling, padding ignored
        mean = mean / np.linalg.norm(mean, axis=1, keepdims=True)   # length 1
        return mean.tolist()
    return embed


def meaning_tool(index, embed):
    """The search_meaning tool (D6). Built and tested, but left out of the Level 4 rerun,
    so before and after send the same tool definitions."""
    from agent.tools.precise import box, form
    from agent.tools.registry import Tool

    def search_meaning(text):
        hits = search(index, embed([text])[0], 3)
        lines = [f"{score:.3f}  {c['where']}  {c['name']}" for score, c in hits]
        return "\n".join(lines) + "\nThese point to where to look. Confirm with search_text."

    description = ("Find code by meaning when you do not know the exact words. Returns the three "
                   "best matches as score, path:line and name. A score only means something next to "
                   "the other scores for the same question. It always answers, even when nothing "
                   "fits: confirm with search_text.")
    return Tool("search_meaning", description,
                form({"text": box("What you are looking for, in your own words")}, ["text"]),
                search_meaning)
