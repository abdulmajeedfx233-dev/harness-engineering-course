"""Cosine, step by step, with two real vectors from the saved index."""
import math
import os

from agent.context.meaning import cosine, load_index
from agent.tools.search import Search

HERE = os.path.dirname(os.path.abspath(__file__))
index = load_index(os.path.join(HERE, "..", "agent", "context", "shop_index.json"))
a = index["queries"]["refund the customer money"]
b = index["queries"]["give the buyer their cash back"]
print(f"model: {index['model']}, {len(a)} numbers per text")
print("refund the customer money :", a[:5], "...")
print("give the buyer their cash back:", b[:5], "...")
products = [round(x * y, 4) for x, y in zip(a[:5], b[:5])]
print("first five pairs multiplied:", products, "...")
dot = sum(x * y for x, y in zip(a, b))
print(f"all {len(a)} pairs multiplied and added (the dot product): {dot:.3f}")
print(f"length of the first arrow {math.sqrt(sum(x * x for x in a)):.3f}, of the second {math.sqrt(sum(x * x for x in b)):.3f}")
print(f"lengths are 1, so cosine = dot product = {cosine(a, b):.3f}")
c = index["queries"]["compute the shipping weight"]
print(f"against 'compute the shipping weight': {cosine(a, c):.3f}")

print("\ncapital letters: the model's tokenizer lower-cases, exact search does not")
print(f"  'Money back' against 'money back': {cosine(index['queries']['Money back'], index['queries']['money back']):.3f}")
root = os.path.join(HERE, "..")
search = Search(root)
for text in ("Money back", "money back"):
    print(f"  search_text {text!r}:", search.search_text(text, "shop").splitlines()[0])
