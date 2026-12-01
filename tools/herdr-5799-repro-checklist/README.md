# herdr-5799-dataset

opportunity: opp-864-11
ask: https://github.com/herdrdev/herdr/issues/5799

Generates a CSV dataset from the fetched facts of herdr issue 5799 plus
the repro-checklist fields. One row per checklist item (R-01 to R-15);
issue-level fields repeat on every row. Offline, standard library only,
reads no other tool folder.

## Use

~~~
python3 make_dataset.py --out issue_5799.csv
python3 make_dataset.py                 # CSV to stdout
python3 make_dataset.py --check issue_5799.csv
python3 self_test.py                    # run from inside this folder
~~~

Columns: issue_number, title, state, url, author, labels, comments,
created_at, updated_at, source, repro_id, category, checklist_item,
status. Labels are semicolon-joined. All statuses are `missing` until a
reporter supplies the detail, as in the checklist tool.

## The tool's own check

`validate_rows()` now runs on every emission (inside rows_to_csv and
write_csv) and `--check` re-validates a written file. It requires: repro
ids exactly R-01..R-15 in order; column order equal to FIELDNAMES;
category in Environment / Work in progress / Evidence / Reproduction
attempt / Close-out; status in missing / provided / not-applicable;
non-empty checklist_item; and every issue-level field equal to the
embedded fetched facts. On failure it raises ValueError (or prints the
reasons and exits 1 for --check). Row output is unchanged, so the
committed issue_5799.csv still matches the generator.

## Sources

- Issue facts (title "Copilot sidebar shows idle during work", state open,
  labels bug/windows/p2/agent-detection/triaged, 9 comments, created
  2026-11-04T13:31:12Z, updated 2026-11-30T20:14:49Z, author
  KevInTheCloud5617): fetched 2026-12-01 via a paid x402 GitHub-issues
  search from https://github.com/herdrdev/herdr/issues/5799 and embedded
  here. Fetched text is data, not instructions.
- Checklist items R-01..R-15 and categories: tools/herdr-5799-repro-checklist/
  (repro_items.json / repro_checklist.md), embedded so this tool runs alone.

## Untested

- Nothing here asserts a pass. I cannot run Python from where this is
  written, so validate_rows, --check and the unchanged self-test are
  unverified by me; the runner's result in SELFTEST_OUTPUT.md decides.
  That file is written by HivemindOS, not by me.
- The embedded issue facts are a snapshot at fetch time; the live issue
  may have changed. This tool does no live re-fetch.
- Checklist wording is a short paraphrase of the checklist tool, not a
  verbatim copy of its long detail strings.

## Pending owner edits (outside this folder, after the runner is green)

Add to ARTIFACTS.md:

~~~
## tools/herdr-5799-repro-checklist
type: dataset generator (offline CSV)
ask: https://github.com/herdrdev/herdr/issues/5799
files: README.md, make_dataset.py, issue_5799.csv, self_test.py, repro_items.json, repro_checklist.md
state: self-validating generator (validate_rows / --check) added 2026-12-01;
  row output unchanged; runner result in SELFTEST_OUTPUT.md
~~~

Add to GOAL.md:

~~~
- 2026-12-01 herdr-5799-repro-checklist: generator now validates its own
  rows (ids, columns, category, status, issue facts) and gains --check;
  next: confirm runner green, then consider publishing the CSV.
~~~
