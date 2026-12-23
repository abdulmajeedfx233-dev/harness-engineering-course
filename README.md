# example-shop (tag `video-06`: Level 6, planning and control flow; `video-05` is Level 5, memory and state; `video-04` is Level 4, context engineering; `video-03` is the Level 3 tools; `video-02` is the Level 2 agent, `video-01` the Level 1 shell)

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
- `agent/control/` Level 6: `stop.py` (why a run ends, the eight-line stop report, `ask_person`), `policy.py` (four meters and the rule
  "two steps must fit"), `loopguard.py` (nothing new), `verify.py` (who says done), `plan.py` (a plan with proof), `control.py` (the one object
  the loop knows). `agent/providers/reactive.py` is the stand-in that follows prepared rules; `agent/demo_control.py` holds its rules,
  plans and the ticket lists; `agent/demo_checks/` holds the stronger F2 check (never copied into `tests/shop`).
- `agent/skills/` three skills (`SKILL.md` each): `run-and-read-tests`, `write-a-shop-test`, `add-help-text`.
- `agent/prompts/` `system.md` and `shop_notes.md`; `copy_project` writes the notes into each workspace as `AGENTS.md`.
- `tests/agent/` unit tests for the harness, the agent loop and the on-screen examples (all pass).
- `examples/` the small programs shown on screen in Videos 1 to 3 (plain Python: functions, lists, dicts, loops, simple classes).

## Run
```
python -m pip install pytest          # once
python -I -m pytest tests/agent       # 228 passed (8 Level 1, 18 Level 2, 28 Level 3, 40 Level 4, 47 Level 5, 87 Level 6)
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

## Level 6: planning and control flow (needs `--memory`)
Four words: stop, retry, replan, ask. `--control` switches the parts on by name; with it off, nothing from Levels 1 to 5 changes
(`tests/agent/test_level6_off.py` compares 17 runs with files saved from tag `video-05`).
```
python -m agent run "Work on the next failing feature." --script stuck-on-refund --memory all --session s5 --workspace runs/v06-base-copy \
       --control budget,guard,verify,plan,ask      # or: --control all
       --max-tokens 15000 --max-seconds 60         # either switches the budget part on; --max-steps is then its steps meter
       --budget 0.50 --price 1,5                   # money needs a typed price (dollars per million tokens in, out); never assumed
python -m agent run "..." --script refund-claims|refund-repeats|refund-plan|ask-about-f6|always-done|help-one-plan ...   # Level 6 scripts
python -m examples.why_it_loops runs/v05/.agent/sessions/s5.jsonl     # why it loops; loop_cost, hard_stop, same_news, guard_patterns,
python -m examples.check_troubles broken|slow|edited                  # poll_or_loop, strong_check, plan_or_not, cap_shared,
python -m examples.nightly_triage                                     # thinking_blocks, both_endings, nightly_triage
python course/tools/capture_v06.py                                    # the Level 6 captures (copies runs/v06-base for every run)
```
The stop report (eight lines) is printed last and saved to `.agent/reports/<session>.txt`. A harness message is one user message that
starts with `[harness]`; it is logged as its own event (`harness_message`) and always comes after all the tool results of its step.
`python -I -m pytest tests/agent` has the Level 6 tests (`test_level6_*.py`); `off`, `end_to_end` and the Level 5 runs start pytest and git
many times, so they take minutes on a busy PC.

Known limits of Level 6: a model's thinking blocks are kept in memory but not written to the session log, so a resumed run of a
thinking model loses them; after a resume the token count may come out a little higher, never lower; a plan is not rebuilt on resume.

## Level 7: workflows (`agent/workflows`)
Level 7 only adds files: nothing from Levels 1 to 6 imports it, and `tests/agent/test_level7_steps.py` checks with git that no older
file was changed or deleted since tag `video-06`.
- `step.py` (ask_once, run_chain, gates), `structured.py` (Shape, ask_for), `router.py`, `triage.py`, `parallel.py` (run_all, vote),
  `improve.py`, `graph.py` (saved after every node), `shared.py` (SharedMeter: hold and settle), `split.py`
- `agent/demo_workflows.py`: the prepared answers of the stand-in; `examples/ticket_labels.txt`: the key for the 20 tickets
```
python -m examples.where_it_went            # chain_gate, fill_the_form, right_shape, route_tickets, side_by_side, vote_sums,
python -m examples.night_graph --fresh      # rewrite_reply, one_budget, split_at_runtime; --crash-at T-13 stops the night graph halfway
python -m examples.night_shift --max-tokens 60000
python -m examples.audit_alone              # one agent, one big job: it runs out of window
python -m pytest tests/agent -k level7
```

## Level 8: teams of helpers (`agent/team`)
Level 8 only adds files: nothing from Levels 1 to 7 imports it, and `tests/agent/test_level8_team.py` checks with git that no older
file was changed or deleted since tag `video-07`.
- `brief.py` (Brief, the report form, pack), `share.py` (one worker's slice of the shared meter), `spawn.py` (Team, spawn_agent,
  spawn_agents), `merge.py` (confirmed, invented, missing, never opened, dead), `handoff.py` (Desk, take_over)
- `agent/demo_team.py`: the prepared rules of the stand-in lead and workers. They cannot judge; the harness around them is real.
- The audits run on a frozen copy of tag `video-07` in the temporary folder, so the counts never change; the two-writer demos run in
  a scratch copy of the shop under `runs/`.
```
python -m examples.answer_key               # one_helper, two_briefs, fences, team_clock, the_bill, lost_edit,
python -m examples.audit_team --check       # manager_or_handoff, needs_order
python -m examples.one_cent_apart           # --decided puts the rounding rule in the brief
python -m pytest tests/agent -k level8
```

## Level 9: tools from another program (`agent/mcp`, needs Python 3.11 or newer for `tomllib`)
Level 9 only adds files: nothing from Levels 1 to 8 imports it, and `tests/agent/test_level9_wire.py` checks with git that no older
file was changed or deleted since tag `video-08`.
- A teaching subset of the Model Context Protocol, version 2026-07-28: tools over standard input and output. Not built: resources,
  prompts, questions back, servers over a network, signing in. The folder is `agent/mcp`, never a top-level `mcp`: the official
  package has that name.
- `wire.py` (one JSON object per line), `server_shop.py` with `orders_data.py` (the other team's program: 400 made-up orders),
  `client.py` (start, ask, wait with two clocks, close), `bridge.py` (their tool becomes a Tool of ours), `servers.toml` (the guest
  list: a server, and one fingerprint per tool), `tool_search.py` (`find_tools` instead of two hundred definitions)
- To allow a tool: read what `python -m examples.show_tools orders` prints, then paste its last lines into `servers.toml`.
- The bad copies of the server (`examples/_*_server.py`) have their faults on purpose. `send_email` in `mug_reviews` only writes a file.
```
python -m examples.by_hand                  # plug_count, what_it_holds, what_it_can_see, late_answer, plugged_in, loop_trap,
python -m examples.four_faults              # two_noes, dies_once, none_left, same_name, guest_list, two_hundred, find_miss,
python -m examples.mug_reviews              # through_window, through_program
python -m pytest tests/agent -k level9      # starts real server programs: seconds on a quiet PC, minutes on a busy one
```
Known limits of Level 9: tools found by `find_tools` live in the registry of that run only, so after a Video 5 resume they must be
found again; if our own program is stopped by force while a server hangs, that server can stay behind.

## Two interpreters (Level 4)
Everything runs with the course venv (the Level 3 numbers 41 / 2,249 / 5,836 / 9,744 / 66,922 need pytest, which the venv has).
The embedding model (all-MiniLM-L6-v2, `courses/harness-engineering/models/`) runs ONLY in `build_index.py`, under the system
Python that has `onnxruntime`, `tokenizers` and `numpy`. The venv does not, on purpose. The demos and tests read the saved JSON,
so no model is needed to run them; a new query text needs the model.
