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

`_csv_text()` now builds every row through the csv module, which quotes a
field containing a comma, quote or newline, so the unedited round-trip and
issue-field checks parse the same 14 columns. The stored REPRO_ITEMS text
and ISSUE facts are unchanged, and self_test.py is not touched.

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

- Nothing here asserts a pass. I cannot run Python from where this is
  written, so the quote fix, the round-trip, --check, the stderr output
  and the exit codes are unverified by me. The runner's
  SELFTEST_OUTPUT.md decides; HivemindOS writes that file, not me. I did not
  read the runner's current result this step.
- self_test.py is unchanged by this step, so it does not yet exercise the
  comma-quoting path directly; it does exercise it through
  `committed issue_5799.csv matches generator output` and the round-trip.
- The embedded issue facts are a snapshot; no live re-fetch happens.

## Check-in 2026-12-02 (this step)

Task was: run self_test.py as-is, commit real output as SELFTEST_OUTPUT.md
only if actually run; do not edit self_test.py or the fixture; fix only
make_dataset.py if the CSV round-trip still fails; otherwise mark untested.

Result: UNTESTED by me. I cannot run Python here, so I did not run
self_test.py, did not write SELFTEST_OUTPUT.md, made no pass claim, and
changed neither self_test.py nor issue_5799.csv nor make_dataset.py.
Added GOAL.md (checkable goal + current task) and this section.
The step data shows a runner run for this folder at 2026-12-02 05:54 UTC
with 0 failures; that is runner evidence only — I did not produce it and
HivemindOS writes SELFTEST_OUTPUT.md. Owner: confirm the runner's
SELFTEST_OUTPUT.md after this commit.
