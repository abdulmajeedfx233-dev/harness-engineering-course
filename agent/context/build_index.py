"""Build shop_index.json with the real embedding model. Run once; not part of the test suite.

    py -3 -I agent/context/build_index.py        (system Python: has onnxruntime, tokenizers, numpy)

The course venv does not have those packages on purpose (D5). Demos and tests read the saved JSON."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SHOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SHOP)

from agent.context.meaning import MODEL_NAME, chunks, cosine, minilm_embedder, save_index  # noqa: E402

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(SHOP)), "models", MODEL_NAME)
OUT = os.path.join(HERE, "shop_index.json")
FOLDERS = ["shop", "tests/shop"]

# The demo queries are saved with the index, so the demos run without the model.
QUERIES = [
    "give the buyer their cash back",       # case 1: meaning finds what exact misses
    "ROUND_DOWN",                           # case 2: exact wins on names
    "where is sales tax added",             # case 3: meaning always answers
    "price of one item",                    # case 4: the top hit is not always right
    "where is place_order called",
    "money back", "Money back",             # capitals are ignored by the model
    "refund the customer money", "compute the shipping weight",   # the smoke test
]


def main():
    started = time.time()
    embed = minilm_embedder(MODEL_DIR)
    chunk_list = chunks(SHOP, FOLDERS)
    vectors = embed([c["text"] for c in chunk_list])
    queries = dict(zip(QUERIES, embed(QUERIES)))
    seconds = time.time() - started
    extra = {"model": MODEL_NAME, "revision": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
             "date": "21 Dec 2026", "folders": FOLDERS, "numbers_per_vector": len(vectors[0])}
    save_index(OUT, chunk_list, vectors, queries, extra)
    print(f"chunks: {len(chunk_list)}")
    print(f"numbers per vector: {len(vectors[0])}")
    print(f"seconds: {seconds:.1f}")
    a, b, c = (queries[q] for q in ("refund the customer money", "give the buyer their cash back",
                                    "compute the shipping weight"))
    print(f"smoke test: money vs cash back {cosine(a, b):.3f}; money vs shipping weight {cosine(a, c):.3f}")
    print("saved", os.path.relpath(OUT, SHOP).replace(os.sep, "/"))


if __name__ == "__main__":
    main()
