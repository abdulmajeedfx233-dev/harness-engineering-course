# example-shop (tag `video-04`: Level 4, context engineering; `video-03` is the Level 3 tools; `video-02` is the Level 2 agent, `video-01` the Level 1 shell)

A tiny made-up online shop for `example.com`, plus the coding-agent harness built
in the Stack Unpacked course "AI Agent Harness Engineering". Every product, price,
name and address is invented. No API keys, no accounts, no network: the model is a
`ScriptedModel` that replays prepared answers.

## Layout
- `shop/` the code the agent maintains (catalog, cart, pricing, orders, refunds).
  It has a seeded bug: `tests/shop/test_refunds.py::test_partial_refund_rounds_to_nearest_cent`
  fails on purpose. The agent fixes it in Level 2.
- `agent/` the harness: `messages.py`, `model.py`, `budget.py`, `transcript.py`, `chat.py`, `loop.py`.
- `agent/tools/` the Level 2 tools (`coding.py`) and the Level 3 tools (`precise.py`): `edit.py` changes one
  spot, `search.py` finds the place, `command.py` runs one program with limits, `limits.py` keeps text short.
- `agent/context/` Level 4: `ledger.py` (what fills the window), `prefix.py` (shared start, cache arithmetic and the dated `PRICES`),
  `clearing.py` (stubs, batches), `checks.py` (needs check, stale copies, notes check), `compact.py` (handover note),
  `window.py` (the policy and the scale-model limit), `meaning.py` (search by meaning from the saved index),
  `build_index.py` (runs the embedding model once) and the generated `shop_index.json` (never hand-edited).
- `agent/prompts/` `system.md` and `shop_notes.md`; `copy_project` writes the notes into each workspace as `AGENTS.md`.
- `tests/agent/` unit tests for the harness, the agent loop and the on-screen examples (all pass).
- `examples/` the small programs shown on screen in Videos 1 to 3 (plain Python: functions, lists, dicts, loops, simple classes).

## Run
```
python -m pip install pytest          # once
python -I -m pytest tests/agent       # 94 passed (8 Level 1, 18 Level 2, 28 Level 3, 40 Level 4)
python -I -m pytest tests/shop        # 1 failed, 5 passed (the seeded bug)
python -I run_checks.py               # everything above, plus the examples
python -m agent.chat                  # chat with the scripted model (type quit to stop)
python -m examples.sampling           # the temperature toy
python -m examples.read_log           # what each logged request held (after a chat)
python -m agent run "Add help text to line_for." --script docstring-edit   # the Level 3 tools
python -m examples.slip_test          # six slips, old tools and new tools
python -m agent run "Add help text to every function in shop/." --script help-everywhere --window   # Level 4 policy
python -m examples.window_ledger      # what fills request 15, by category
python -m examples.before_after       # Video 3 harness against the Level 4 policy
py -3 -I agent/context/build_index.py # rebuilds shop_index.json with the real model (needs system Python with onnxruntime)
```

## Two interpreters (Level 4)
Everything runs with the course venv (the Level 3 numbers 41 / 2,249 / 5,836 / 9,744 / 66,922 need pytest, which the venv has).
The embedding model (all-MiniLM-L6-v2, `courses/harness-engineering/models/`) runs ONLY in `build_index.py`, under the system
Python that has `onnxruntime`, `tokenizers` and `numpy`. The venv does not, on purpose. The demos and tests read the saved JSON,
so no model is needed to run them; a new query text needs the model.
