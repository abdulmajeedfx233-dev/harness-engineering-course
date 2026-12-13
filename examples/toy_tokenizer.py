"""A TEACHING TOY. Real tokenizers learn their vocabulary from data and
differ per model. Never use these counts as real token counts."""
VOCAB = ["refund", " refund", " the", " order", " for", " customer", " shop",
         "please", "example", ".com", "shop", "order", "s", "/", " "]

# Longest pieces first, so "refund" is tried before "r".
LONGEST_FIRST = sorted(VOCAB, key=len, reverse=True)


def toy_tokenize(text):
    pieces = []
    i = 0                                   # where we are in the text
    while i < len(text):
        match = text[i]                     # fallback: one single character
        for piece in LONGEST_FIRST:
            if text.startswith(piece, i):   # does the text at position i start with piece?
                match = piece
                break                       # longest first, so stop at the first hit
        pieces.append(match)
        i = i + len(match)                  # jump past the piece we just took
    return pieces


def toy_ids(pieces):
    ids = []
    for piece in pieces:
        if piece in VOCAB:
            ids.append(VOCAB.index(piece))  # its position in the vocabulary
        else:
            ids.append(1000 + ord(piece))   # ord gives a character's number
    return ids


if __name__ == "__main__":
    samples = [
        "refund the order",
        "refund the doohickey",
        "refund order 1042",
        "total += line.total",
        "please refund the order for the shop customer",
        "https://example.com/shop/orders/1042?ref=ab12",
    ]
    for text in samples:
        pieces = toy_tokenize(text)
        print(len(text), "chars ->", len(pieces), "pieces:", pieces)
    print("ids:", toy_ids(toy_tokenize("refund order 1042")))
