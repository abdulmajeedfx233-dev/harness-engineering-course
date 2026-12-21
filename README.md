# example-shop (tag `video-05`: Level 5, memory and state; `video-04` is Level 4, context engineering; `video-03` is the Level 3 tools; `video-02` is the Level 2 agent, `video-01` the Level 1 shell)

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
- `agent/memory/` Level 5: `session.py` (the log, replay, fingerprint, summary), `resume.py` (settle open calls, carry on),
  `checkpoint.py` (a git commit per verified step, only in the workspace's own repository), `tasks.py` (feature list, progress diary,
  start-up brief), `notes.py` (notes with rules, scores, the audit and clean-up), `skills.py`, `tools.py` (the memory tools),
  `runner.py` (the commands), `build_memory_index.py` (runs the embedding model once) and the generated `memory_index.json`.
- `agent/skills/` three skills (`SKILL.md` each): `run-and-read-tests`, `write-a-shop-test`, `add-help-text`.
- `agent/prompts/` `system.md` and `shop_notes.md`; `copy_project` writes the notes into each workspace as `AGENTS.md`.
- `tests/agent/` unit tests for the harness, the agent loop and the on-screen examples (all pass).
- `examples/` the small programs shown on screen in Videos 1 to 3 (plain Python: functions, lists, dicts, loops, simple classes).

## Run
```
python -m pip install pytest          # once
python -I -m pytest tests/agent       # 141 passed (8 Level 1, 18 Level 2, 28 Level 3, 40 Level 4, 47 Level 5)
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

## Level 5: memory and state (needs git)
Level 5 uses git inside each workspace (a copy under `runs/`, which is git-ignored): `python -m agent init` and `--memory git`
make the workspace a repository of its own, on its own branch `agent/work`, and refuse to run git anywhere else.
```
python -m agent init --workspace runs/v05                       # feature list, diary, repository, baseline commit (once)
python -m agent run "Add help text to every function in shop/." --script help-everywhere-features \
       --memory log,git,features --session s1 --workspace runs/v05   # parts: log, git, features, notes, skills, or all
python -m agent sessions --workspace runs/v05 [--detail s1]     # what each session log says
python -m agent resume s1 --workspace runs/v05                  # carry on after a stop (replay, settle open calls)
python -m agent status --workspace runs/v05 --memory all        # the start-up brief and its size
python -m agent revert --workspace runs/v05                     # back to the last checkpoint
python -m agent tidy-notes --workspace runs/v05 [--dry-run]     # audit the notes: stale, duplicate, wrong, poisoned
python -m agent run ... --crash-in-tool 9                       # demo switch: end the process (exit 3) after step 9's tool ran
py -3 -I agent/memory/build_memory_index.py                     # rebuilds memory_index.json with the real model
```
Without `--memory`, `run` behaves exactly as in Level 4. Session logs and notes live in `.agent/` (git-ignored, append-only,
never rewound); `features.json` and `PROGRESS.md` are committed with the code. Level 5 captures: `python course/tools/capture_v05.py`.

## Two interpreters (Level 4)
Everything runs with the course venv (the Level 3 numbers 41 / 2,249 / 5,836 / 9,744 / 66,922 need pytest, which the venv has).
The embedding model (all-MiniLM-L6-v2, `courses/harness-engineering/models/`) runs ONLY in `build_index.py`, under the system
Python that has `onnxruntime`, `tokenizers` and `numpy`. The venv does not, on purpose. The demos and tests read the saved JSON,
so no model is needed to run them; a new query text needs the model.
