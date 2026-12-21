"""Same start, cheaper step: how much of each request starts exactly like the one before."""
from agent.context.prefix import label_count, layout, request_rows
from examples._run4 import run_job

run = run_job()
window = run["window"]
layouts = [layout(q, window.tools) for q in window.requests]
rows = request_rows(layouts)
print("request  length  shared   fresh")
for number, (length, shared) in enumerate(rows, start=1):
    print(f"{number:7}  {length:6,}  {shared:6,}  {length - shared:6,}")
length = sum(length for length, _ in rows)
fresh = sum(length - shared for length, shared in rows)
print(f"all {len(rows)}: {length:,} characters, {fresh:,} fresh (a share of {fresh / length:.4f}, about {round(fresh * 100 / length)} percent)")
print(f"(a layout is the ledger parts, each behind a short label: request 15 has "
      f"{label_count(window.requests[-1], window.tools)} labels)")
