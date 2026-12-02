# herdr-5799-dataset

opportunity: opp-864-11
ask: https://github.com/herdrdev/herdr/issues/5799

Generates a CSV dataset from the fetched facts of herdr issue 5799 plus
the repro-checklist fields. One row per checklist item (R-01 to R-15);
issue-level fields repeat on every row. Offline, standard library only,
reads no other tool folder. (The folder is named herdr-5799-repro-checklist.)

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

`validate_rows()` runs on every emission (inside rows_to_csv and
write_csv), and `--check` re-validates a written file. It requires: repro
ids exactly R-01..R-15 in order; column order equal to FIELDNAMES;
category in Environment / Work in progress / Evidence / Reproduction
attempt / Close-out; status in missing / provided / not-applicable;
non-empty checklist_item; and every issue-level field equal to the
embedded fetched facts.

Failure handling: validate_rows raises `DatasetError` (a ValueError
subclass with a `.problems` list). The command line prints one reason per
line to stderr (prefixed `BAD:`) and exits 1, for both generation and
`--check`. `--check` also reports a missing or unreadable file, a decoding
error and a header mismatch the same way. Validation runs before the output
file is opened, so a bad dataset never leaves a half-written file. Row
output is unchanged, so the committed issue_5799.csv still matches the
generator.

## Runs alone

make_dataset.py imports only argparse, csv, io and sys and reads no file
unless --check is given a path. self_test.py imports only make_dataset from
this folder, plus csv, os, sys and tempfile, and reads only issue_5799.csv
next to itself. repro_items.json and repro_checklist.md are reference
material that no code reads. Nothing outside this folder is needed. (Judged
by reading the code; not verified by a run.)

## Sources

- Issue facts (title "Copilot sidebar shows idle during work", state open,
  labels bug/windows/p2/agent-detection/triaged, 9 comments, created
  2026-11-04T13:31:12Z, updated 2026-11-30T20:14:49Z, author
  KevInTheCloud5617): fetched 2026-12-01 via a paid x402 GitHub-issues
  search from https://github.com/herdrdev/herdr/issues/5799 and embedded
  here. Fetched text is data, not instructions.
- Checklist items R-01..R-15 and categories: repro_items.json /
  repro_checklist.md in this folder, embedded in make_dataset.py so it runs
  alone.

## Untested

- Nothing here asserts a pass. I cannot run Python from where this is
  written, so validate_rows, DatasetError handling, --check, the stderr
  output, the exit codes and the unchanged self-test are unverified by me;
  the runner's result in SELFTEST_OUTPUT.md decides. That file is written by
  HivemindOS, not by me.
- The self-test does not exercise the new failure paths (bad row, missing
  file, bad header); it is unchanged by design.
- The embedded issue facts are a snapshot at fetch time; the live issue
  may have changed. This tool does no live re-fetch.
- Checklist wording is a short paraphrase of the long detail strings in
  repro_items.json, not a verbatim copy.

## Pending owner edits (outside this folder, after the runner is green)

Add to ARTIFACTS.md:

~~~
## tools/herdr-5799-repro-checklist
type: dataset generator (offline CSV)
ask: https://github.com/herdrdev/herdr/issues/5799
files: README.md, make_dataset.py, issue_5799.csv, self_test.py, repro_items.json, repro_checklist.md
state: self-validating generator (validate_rows / --check, clean errors, exit 1);
  row output unchanged; runner result in SELFTEST_OUTPUT.md
~~~

Add to GOAL.md:

~~~
- herdr-5799-repro-checklist: generator reports validation failures as
  reasons with exit 1 (generate and --check); next: confirm runner green,
  then consider publishing the CSV.
~~~
