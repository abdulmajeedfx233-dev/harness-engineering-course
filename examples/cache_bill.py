"""The cache bill: arithmetic on measured sizes with published multipliers. Not a bill."""
import json
import os

from agent.context.prefix import PRICES, cache_units, minimum_chars, shared_start
from agent.providers.messages_style import MessagesStyle
from examples._run4 import fresh_total, run_job, units

HERE = os.path.dirname(os.path.abspath(__file__))
rows, fresh = fresh_total(run_job())
plain = sum(length for length, _ in rows)
print(f"arithmetic on measured sizes, not a bill. Multipliers read {PRICES['date_read']} from")
print(f"  {PRICES['source']}")
if PRICES["write_5m"] is None or PRICES["read"] is None:
    print("cache figures: not yet checked")
else:
    print(f"write {PRICES['write_5m']}, read {PRICES['read']}, lifetime {PRICES['lifetime_minutes']} minutes, "
          f"demo minimum {PRICES['demo_minimum_tokens']:,} tokens = {minimum_chars():,} characters (Video 1's rule)")
    no_cache, cached = units(rows)
    print(f"long way: {plain:,} characters. Without a cache: {no_cache:,} units. With one: {cached:,} units.")
    print("one unit = the price of one normal character with no cache. Each request, fresh x write + shared x read:")
    write, read = PRICES["write_5m"], PRICES["read"]
    per_request = [(length - shared) * write + shared * read for length, shared in rows]
    for number in (1, 2, 3):
        length, shared = rows[number - 1]
        print(f"  request {number:2}: {length - shared:7,} x {write} + {shared:7,} x {read} = {per_request[number - 1]:9,.2f}")
    middle = sum(per_request[3:-1])
    print(f"  requests 4 to 14 the same way, added: {middle:9,.2f}")
    length, shared = rows[-1]
    print(f"  request 15: {length - shared:7,} x {write} + {shared:7,} x {read} = {per_request[-1]:9,.2f}")
    print(f"  all fifteen added: {sum(per_request):,.0f} units (the same as above)")
    share = fresh / plain
    print(f"the shares: fresh {fresh:,} / all {plain:,} = {share:.4f}; shared {plain - fresh:,} / all {plain:,} = {1 - share:.4f}")
    shortcut = plain * (share * PRICES["write_5m"] + (1 - share) * PRICES["read"])
    print(f"shortcut: {plain:,} x ({share:.4f} x {PRICES['write_5m']} + {1 - share:.4f} x {PRICES['read']}) = {shortcut:,.0f}")
    print(f"a prefix nobody reuses costs {PRICES['write_5m']} per character against 1: cache only what repeats")
    print("sanity:")
    print("  both multipliers 1 gives the plain bill:", cache_units(rows, 1, 1, minimum_chars())[1] == plain)
    print("  identical requests share everything:", shared_start("abcdef", "abcdef") == 6)
    print("  a changed first character shares nothing:", shared_start("abcdef", "xbcdef") == 0)

print("\nthe cache fields in a response (a HAND-WRITTEN sample in the documented shape, examples/sample_usage.json):")
with open(os.path.join(HERE, "sample_usage.json"), encoding="utf-8") as f:
    sample = json.load(f)
usage = MessagesStyle().from_response(sample).usage
for name in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"):
    print(f"  {name:<30}{usage[name]:>6,}")
whole = usage["input_tokens"] + usage["cache_creation_input_tokens"] + usage["cache_read_input_tokens"]
print(f"  all input = the three input fields added: {whole:,}")
print(f"OpenAI's field (documented {PRICES['date_read']}): usage.input_tokens_details.cached_tokens")
print("real numbers come in Level 15")
