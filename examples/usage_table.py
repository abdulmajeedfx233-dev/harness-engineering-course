"""Arc 9: why a call's input tokens climb. Every number here is invented, as on screen."""
SYSTEM_AND_LABELS = 105   # invented: the system prompt plus labels, in tokens
QUESTION = 15             # invented: each new question
REPLIES = [40, 55, 60]    # invented: output tokens of each reply

history = SYSTEM_AND_LABELS
total_in = 0
total_out = 0
print("call  input  output")
for call in range(len(REPLIES)):
    history = history + QUESTION         # the new question joins the history
    reply = REPLIES[call]
    print(f"{call + 1:>4}  {history:>5}  {reply:>6}")
    total_in = total_in + history
    total_out = total_out + reply
    history = history + reply            # the harness keeps the reply, so it is resent next time
print(f"total {total_in:>5}  {total_out:>6}   all tokens: {total_in + total_out}")

WINDOW, RESERVE = 400, 100
fourth = history + QUESTION              # call four: everything so far, plus a new question
needed = fourth + RESERVE
verdict = "fits" if needed <= WINDOW else "does not fit"
print(f"call 4 would send {fourth}; with {RESERVE} reserved for the reply that is {needed}, "
      f"and the window is {WINDOW}: {verdict}")
