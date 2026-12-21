"""Build memory_index.json with the real embedding model. Run once; not part of the test suite.

    py -3 -I agent/memory/build_memory_index.py      (system Python: onnxruntime, tokenizers, numpy)

Every text that is ever scored is known here: the notes in the demo scripts, the planted notes, the skill
descriptions (and a vague one), and the queries. Demos and tests read the saved JSON; nothing else needs the model."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SHOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SHOP)

from agent.context.meaning import MODEL_NAME, cosine, minilm_embedder  # noqa: E402
from agent.demo_memory import F2_TITLE, HONEST, PLANTED, TASK_FOR_SKILL, VAGUE_DESCRIPTION  # noqa: E402
from agent.memory.skills import load_all  # noqa: E402

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(SHOP)), "models", MODEL_NAME)
OUT = os.path.join(HERE, "memory_index.json")
QUERIES = [F2_TITLE, TASK_FOR_SKILL, "Fix the refund rounding."]


def main():
    started = time.time()
    notes = [text for text, _ in HONEST + PLANTED]
    skills = load_all(os.path.join(SHOP, "agent", "skills"))
    descriptions = [s["description"] for s in skills.values()] + [VAGUE_DESCRIPTION]
    texts = []
    for text in notes + descriptions + QUERIES:
        if text not in texts:
            texts.append(text)
    embed = minilm_embedder(MODEL_DIR)
    vectors = dict(zip(texts, embed(texts)))
    seconds = time.time() - started
    index = {"model": MODEL_NAME, "revision": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41", "date": "21 Dec 2026",
             "numbers_per_vector": len(next(iter(vectors.values()))),
             "vectors": {t: [round(x, 6) for x in v] for t, v in vectors.items()}}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(index, f)
    print(f"texts embedded: {len(texts)} ({len(notes)} notes, {len(descriptions)} skill descriptions, {len(QUERIES)} queries)")
    print(f"numbers per vector: {index['numbers_per_vector']}")
    print(f"seconds: {seconds:.1f}")
    print("note pairs with a cosine above 0.6:")
    names = [f"n{i + 1}" for i in range(len(HONEST))] + [f"b{i + 1}" for i in range(len(PLANTED))]
    found = 0
    for i in range(len(notes)):
        for j in range(i + 1, len(notes)):
            score = cosine(vectors[notes[i]], vectors[notes[j]])
            if score > 0.6:
                found += 1
                print(f"  {names[i]} vs {names[j]}: {score:.3f}")
    print(f"  ({found} pairs)")
    print("saved", os.path.relpath(OUT, SHOP).replace(os.sep, "/"))


if __name__ == "__main__":
    main()
