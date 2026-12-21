---
name: add-help-text
description: Add a one-line help text (a docstring) under a function's first line. Use it when a function in shop/ has none.
---
# Add help text to a function

1. Find the functions: `search_text` for `def ` in the folder `shop`.
2. `view_file` the file first. `replace_text` refuses a file you have not viewed, or one that changed since.
3. Copy the whole `def` line exactly, with its type notes: `def line_for(self, sku: str) -> OrderLine:`. A line typed from memory will not match.
4. Make one `replace_text` per function: `old_text` is the `def` line, `new_text` is the same line, then a new line with the help text in triple quotes, indented four spaces more than the `def`.
5. Say what the function does in one short sentence, in plain words. Do not repeat its name.
6. A function that already has help text is left alone: `to_money`, `line_total`, `price_of` and `refund_amount` have it.
7. Run `run_tests` after each file. The counts must stay `1 failed, 5 passed`.

A person approves each edit, so keep each one small.
