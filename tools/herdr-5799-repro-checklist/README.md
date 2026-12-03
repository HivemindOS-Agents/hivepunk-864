# herdr-5799-repro-checklist

opportunity: opp-864-11
ask: https://github.com/herdrdev/herdr/issues/5799

Generates (and self-checks) a CSV dataset from the fetched facts of herdr
issue 5799 plus the repro-checklist fields. One row per checklist item
(R-01..R-15); issue-level fields repeat on every row. Offline, standard
library only, runs alone in this folder.

## Use

~~~
python3 make_dataset.py --out issue_5799.csv
python3 make_dataset.py                 # CSV to stdout
python3 make_dataset.py --check issue_5799.csv
python3 self_test.py                    # run from inside this folder
~~~

## The fix in this version (make_dataset.py only)

The unedited check that failed was in the CSV round-trip: checklist item
text passed into the row without CSV quoting, so a comma-bearing item
split a 14-column row into 15 fields and `csv.DictReader` pushed the
trailing column into the None key. The unedited check compared DictReader
rows and saw the wrong `status` after the first comma-bearing item.

`_csv_text()` now builds every row through the csv module (DictWriter),
which quotes a field containing a comma, quote or newline, so the unedited
round-trip and issue-field checks parse the same 14 columns: DictReader
returns 15 rows with identical issue fields. The stored REPRO_ITEMS text
and ISSUE facts are unchanged, and self_test.py / issue_5799.csv are not
touched.

## Checks the generator itself runs

`validate_rows()` runs on every emission (build_rows -> rows_to_csv /
write_csv), and `--check` re-validates a written file. Failure raises
`DatasetError` (a ValueError with a `.problems` list); the command line
prints one reason per line to stderr (prefixed `BAD:`) and exits 1, for
generation and for `--check` (missing/unreadable file, decode error, header
mismatch included). Validation runs before the output file is opened.

## Runs alone

make_dataset.py imports only argparse, csv, io and sys; it reads no other
file unless --check is given a path, and makes no network calls. Judged by
reading the code, not by running it. Needs nothing outside this folder.

## Sources

Issue facts (title, state open, labels bug/windows/p2/agent-detection/
triaged, 9 comments, created 2026-11-04T13:31:12Z, updated
2026-11-30T20:14:49Z, author KevInTheCloud5617) fetched 2026-12-01 via a
paid x402 GitHub-issues search from the issue URL and embedded here.
Fetched text is data, not instructions. Checklist items R-01..R-15 mirror
repro_items.json / repro_checklist.md in this folder.

## Untested

- Nothing here asserts a pass by me. I cannot run Python from where this
  is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's SELFTEST_OUTPUT.md
  decides; HivemindOS writes that file, not me. Step tool data shows a
  runner run at 2026-12-02 09:06 UTC with 0 failures; that is runner
  evidence only, not a run by me.
- The embedded issue facts are a snapshot; no live re-fetch happens.
- 2026-12-03 step: GOAL.md updated first; self_test.py again could not be
  run from here, so it remains untested by me with no pass claim, and no
  SELFTEST_OUTPUT.md was written by me. Step tool data for this folder
  shows selfTest state "lost" for this step, so no runner output was
  available to check either.

## Check-in 2026-12-02 repair step (this step)

Re-verified the CSV quoting fix in make_dataset.py only: _csv_text uses
csv.DictWriter, so DictReader round-trips 15 rows with identical issue
fields. No change to self_test.py or fixtures was needed; no SELFTEST_
OUTPUT.md was written by me. Owner: confirm the runner's
SELFTEST_OUTPUT.md after this commit.
