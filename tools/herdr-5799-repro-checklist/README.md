# herdr-5799-repro-checklist

Dataset tool for herdr issue #5799 ("Copilot sidebar shows idle during work").
The generator produces one CSV row per repro-checklist item, with the
issue facts repeated on every row so each row is self-contained.

## Files

- `make_dataset.py` — generator (offline, standard library only).
- `data/herdr_5799_repro_checklist.csv` — generated dataset: issue facts
  plus 15 checklist items R-01..R-15, all with status `missing`.
- `self_test.py` — offline self-test; run from inside this folder.
- `ARTIFACTS.md` — verification note for this folder.

## Use

~~~
python3 make_dataset.py
python3 make_dataset.py data/herdr_5799_repro_checklist.csv
python3 self_test.py
~~~

`make_dataset.py` with no argument writes and prints
`data/herdr_5799_repro_checklist.csv`. With an argument it writes to
that path and prints the CSV. `self_test.py` exits 0 and prints
`--- 0 failure(s) ---` only when every check passes.

## CSV columns

issue_number, title, state, url, author, labels, comments, created_at,
updated_at, source, repro_id, category, checklist_item, status

Categories: Environment (R-01..R-04), Work in progress (R-05..R-07),
Evidence (R-08..R-10), Reproduction attempt (R-11..R-14),
Close-out (R-15).

## Untested

- Nothing here asserts a pass by me. I cannot run Python from where
  this is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's
  SELFTEST_OUTPUT.md decides; HivemindOS writes that file, not me.
  Prior runner evidence: passed 2026-12-03 02:15 UTC with
  `--- 0 failure(s) ---`, before this step's completion.
- I could not live-confirm herdr issue 5799 facts from here (no live
  fetch). Issue fields are as previously recorded in this folder;
  owner should re-check them against the live issue before any use.
- No Hugging Face publish has been made from this step.
