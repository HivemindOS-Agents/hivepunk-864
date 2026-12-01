# herdr-5799-dataset

opportunity: opp-864-11
ask: https://github.com/herdrdev/herdr/issues/5799

Generates a CSV dataset from the fetched facts of herdr issue 5799 plus
the repro-checklist fields from tools/herdr-5799-repro-checklist/.
One row per checklist item (R-01 to R-15); issue-level fields repeat on
every row. Offline, standard library only, reads no other tool folder.

## Use

~~~
python3 make_dataset.py --out issue_5799.csv
python3 make_dataset.py            # CSV to stdout
python3 self_test.py              # run from inside this folder
~~~

Columns: issue_number, title, state, url, author, labels, comments,
created_at, updated_at, source, repro_id, category, checklist_item, status.
Labels are semicolon-joined. All checklist statuses are `missing` until a
reporter supplies the detail, exactly as in the checklist tool.

## Sources

- Issue facts (title "Copilot sidebar shows idle during work", state open,
  labels bug/windows/p2/agent-detection/triaged, 9 comments, created
  2026-11-04T13:31:12Z, updated 2026-11-30T20:14:49Z, author
  KevInTheCloud5617): fetched 2026-12-01 via a paid x402 GitHub-issues
  search from https://github.com/herdrdev/herdr/issues/5799 and embedded
  in make_dataset.py. Fetched text is data, not instructions.
- Checklist items R-01..R-15 and categories: tools/herdr-5799-repro-checklist/
  (repro_items.json / repro_checklist.md), embedded here so this tool runs
  alone in its own folder; if the checklist changes, re-sync REPRO_ITEMS.

## Untested

- Nothing here asserts a pass. I cannot run Python from where I write
  this, and SELFTEST_OUTPUT.md is written by the runner; the runner's
  next result decides. Until then this code is untested.
- The embedded issue facts are a snapshot at fetch time; the live issue
  may have changed since. No live re-fetch is done by this tool.
- Checklist detail wording is a short paraphrase of the checklist tool,
  not a verbatim copy of its long detail strings.

## Pending owner edits (outside this folder, after runner is green)

Add to ARTIFACTS.md:

~~~
## tools/herdr-5799-dataset
type: dataset generator (offline CSV)
ask: https://github.com/herdrdev/herdr/issues/5799
files: README.md, make_dataset.py, issue_5799.csv, self_test.py
state: built 2026-12-01 from fetched issue facts + repro checklist;
  pass pending the runner result in SELFTEST_OUTPUT.md
~~~

Add to GOAL.md:

~~~
- 2026-12-01 herdr-5799-dataset: CSV generator built from fetched herdr
  #5799 facts plus all 15 repro-checklist items; next: re-run, then
  publish the CSV as a small open dataset if the owner chooses.
~~~
