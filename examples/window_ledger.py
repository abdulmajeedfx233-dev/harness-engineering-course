"""What is in the window? The ledger of request 15, by category."""
from agent.context.ledger import bar, definitions_size, ledger, size, total
from examples._run4 import run_job

run = run_job()
window = run["window"]
request = window.requests[-1]
rows = ledger(request, window.tools)
print(f"request {len(window.requests)}, sorted by category (characters):")
print(bar(rows))
history = sum(size(m) for m in request)
print(f"history {history:,} (the number Video 3 counted) + tool definitions {definitions_size(window.tools):,}"
      f" = {total(rows):,}")
sizes = window.sizes()
print(f"all {len(sizes)} requests together, with definitions: {sum(sizes):,}")
stable = definitions_size(window.tools)
print(f"shortcut: {len(sizes)} x {stable:,} = {len(sizes) * stable:,}, plus the history parts "
      f"{sum(sizes) - len(sizes) * stable:,} = {sum(sizes):,}")
