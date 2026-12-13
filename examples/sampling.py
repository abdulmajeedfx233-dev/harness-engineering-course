"""Toy next-token sampling: scores -> probabilities -> a choice."""
import math
import random

WORDS = ["refund", "return", "replace", "ignore", "banana"]
SCORES = [2.0, 1.5, 1.0, 0.2, -1.0]   # made-up scores, already highest first


def softmax(scores, temperature=1.0):
    scaled = []
    for s in scores:
        scaled.append(s / temperature)      # 1. divide by the temperature
    top = max(scaled)
    powers = []
    for s in scaled:
        powers.append(math.exp(s - top))    # 2. subtract the biggest, 3. e to the power
    total = sum(powers)
    probs = []
    for p in powers:
        probs.append(p / total)             # 4. divide by the total: they add up to 1
    return probs


def pick(temperature, rng):
    if temperature == 0:                    # can't divide by zero: zero means "greedy"
        return WORDS[0]                     # the top-scoring word
    probs = softmax(SCORES, temperature)
    return rng.choices(WORDS, weights=probs)[0]   # a weighted dice roll


def top_p_keep(probs, p):
    """Keep the most likely words until their probabilities add up to p."""
    kept = []
    total = 0.0
    for i in range(len(WORDS)):             # WORDS is already most likely first
        kept.append(WORDS[i])
        total = total + probs[i]
        if total >= p:
            break
    return kept


if __name__ == "__main__":
    for t in [0.2, 1.0, 2.0]:
        probs = softmax(SCORES, t)
        print("T =", t, [round(p, 2) for p in probs])
    rng = random.Random(7)                  # a fixed seed: you get the same picks as me
    for t in [0, 0.2, 1.0, 2.0]:
        counts = {}
        for _ in range(20):
            word = pick(t, rng)
            counts[word] = counts.get(word, 0) + 1
        print("20 picks at T =", t, counts)
    print("top-p 0.9 keeps:", top_p_keep(softmax(SCORES, 1.0), 0.9))
