---
name: run-and-read-tests
description: Run the shop's tests and read the result. Use it before a change to see what already fails, and after every change to check it.
---
# Run and read the tests

1. Call `run_tests`. It always runs `pytest -q tests/shop` and takes no inputs.
2. Read the first line: it holds the counts, for example `1 failed, 5 passed`.
3. Each `FAILED` line names one test and the first thing that was wrong.
4. In this shop one test fails on purpose: `test_partial_refund_rounds_to_nearest_cent`. Before any change the counts are `1 failed, 5 passed`. That is the baseline.
5. After a change, compare with the baseline. The same one failure is fine. A different failing test, or a larger count, means your change broke something: undo it before you go on.
6. Say the counts in your answer, with the baseline next to them, so a person can see whether anything got worse.

Do not edit anything under `tests/shop/` just to make a failure go away.
