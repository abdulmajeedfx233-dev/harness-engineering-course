"""Two small bits of Python for Level 3: find a piece of text, and number some lines."""
order = "one mug, one tee"

spot = order.find("tee")                # where does it start? Python counts from zero
print(spot)
print(order.find("cap"))                # minus one means: it isn't there

before, after = order[:spot], order[spot + len("tee"):]
print(before + "cap" + after)           # everything around the spot stays as it was

for number, line in enumerate(["a mug", "a tee"], start=1):
    print(number, line)
