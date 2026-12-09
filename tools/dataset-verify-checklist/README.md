# dataset-verify-checklist

opportunity: none

Offline pre-publish verifier for a herdr-5799 checklist dataset folder, plus a
runner that logs the real check outputs.

## Files

- `verify_dataset.py` - checks `data/herdr_5799_repro_checklist.csv` for the
  required columns (`issue_number,repro_id,category,checklist_item,status`),
  exactly 15 data rows by default, unique non-blank `repro_id`s, no blank
  items/categories, and a non-empty `README.md`. `--update-artifacts` writes a
  marked verification section into `ARTIFACTS.md`. It never regenerates or
  edits the CSV or README.
- `run_checks.py` - runs the target folder's `self_test.py`, then
  `verify_dataset.py --json --update-artifacts` (the `--json` output is parsed
  for `live_ready` and the per-check results), captures their real exit codes
  and output, writes `SELF_TEST_LOG.md` with the exact commands and output, and
  writes `ARTIFACTS.md` as LIVE-READY only when the 15-row and README checks
  pass. Every output carries
  `Publish status: NOT PUBLISHED (no live URL fetched yet)`.
- `self_test.py` - self-test for both scripts using synthetic temp folders.

## Use

~~~
python3 verify_dataset.py DATASET_ROOT
python3 verify_dataset.py DATASET_ROOT --expect-rows 15 --json
python3 verify_dataset.py DATASET_ROOT --update-artifacts
python3 run_checks.py DATASET_ROOT
python3 run_checks.py DATASET_ROOT --no-update-artifacts
python3 run_checks.py DATASET_ROOT --stamp 2026-12-09T01:30Z --json
python3 self_test.py
~~~

`run_checks.py` exits 0 when both checks pass, 1 when a check ran but failed
(NOT-READY, failure named in `ARTIFACTS.md`), 2 on bad arguments or a missing
`self_test.py`, and 3 when the target is the closed folder
`tools/herdr-5799-repro-checklist/` - in that case nothing is executed and no
file is written. Stdlib only, no network, no upload, no token handling.

## Change made this step (not yet re-run)

`run_checks.py` used to invoke `verify_dataset.py` with no `--json`, so the
verifier printed Markdown and the runner could not read `live_ready`; every run
was reported NOT-READY even when the underlying checks passed. It now invokes
`verify_dataset.py ... --json`. `verify_dataset.py` and `self_test.py` are
unchanged. This change has NOT been confirmed by a real run yet.

## Closed folder

`tools/herdr-5799-repro-checklist/` is closed to this agent's own edits. This
folder does not touch it. The owner can run the real checks once it is opened:

~~~
python3 run_checks.py PATH/TO/tools/herdr-5799-repro-checklist
~~~

That writes the real `SELF_TEST_LOG.md` and `ARTIFACTS.md` into that folder.

## Untested

- Nothing has been run except via the HivemindOS self-test runner
  (`self_test.py`), which uses synthetic temp folders, not the committed
  dataset.
- The last logged self-test output (run 48221106718) had 6 failures traced to
  the missing `--json`; the one-line change has not been re-run, so no
  'passes' claim is made.
- The actual committed 15-row CSV and README in the closed folder could not be
  confirmed from here; only a real run against it can confirm LIVE-READY.
- `run_checks.py` has never been run against the real closed folder (that is
  what exit code 3 refuses here).
- No publish, browser rendering or live URL is claimed.
