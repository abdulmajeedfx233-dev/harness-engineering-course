# example-shop (tag `video-01`: the Level 1 shell, plus the Level 2 agent the opening of Video 1 previews)

A tiny made-up online shop for `example.com`, plus the coding-agent harness built
in the Stack Unpacked course "AI Agent Harness Engineering". Every product, price,
name and address is invented. No API keys, no accounts, no network: the model is a
`ScriptedModel` that replays prepared answers.

## Layout
- `shop/` the code the agent maintains (catalog, cart, pricing, orders, refunds).
  It has a seeded bug: `tests/shop/test_refunds.py::test_partial_refund_rounds_to_nearest_cent`
  fails on purpose. The agent fixes it in Level 2.
- `agent/` the harness: `messages.py`, `model.py`, `budget.py`, `transcript.py`, `chat.py`.
- `tests/agent/` unit tests for the harness, the agent loop and the on-screen examples (all pass).
- `examples/` the small programs shown on screen in Video 1 (plain Python: functions, lists, dicts, loops, simple classes).

## Run
```
python -m pip install pytest          # once
python -I -m pytest tests/agent       # 19 passed (8 for the Level 1 shell, 11 for the Level 2 agent)
python -I -m pytest tests/shop        # 1 failed, 5 passed (the seeded bug)
python -I run_checks.py               # everything above, plus the examples
python -m agent.chat                  # chat with the scripted model (type quit to stop)
python -m examples.sampling           # the temperature toy
python -m examples.read_log           # what each logged request held (after a chat)
```
