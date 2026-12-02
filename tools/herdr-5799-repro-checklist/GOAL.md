# Goal — herdr-5799-repro-checklist

Checkable goal: `python3 self_test.py`, run from inside this folder with no network and no files from outside it, exits 0 and prints `--- 0 failure(s) ---`. Its checks include: header/fieldnames match, 15 rows R-01..R-15 in order, issue fields for herdr #5799 identical on every row, CLI output round-trips, and committed issue_5799.csv matches generator output.

Current task (2026-12-02 repair step): smallest change to make_dataset.py only (never self_test.py or fixtures) so the original unedited failing check passes: CSV quoting/round-trip so DictReader returns 15 rows with identical issue fields.

Status this step: fix present in make_dataset.py via csv.DictWriter in _csv_text; self_test.py and issue_5799.csv untouched. Marked untested by me: I cannot run Python from where this is written, so I did not run self_test.py, wrote no SELFTEST_OUTPUT.md, and claim no pass. Step tool data shows a runner run at 2026-12-02 09:06 UTC with 0 failures; that is runner evidence only, and HivemindOS writes SELFTEST_OUTPUT.md. Next checkable step: read the runner's SELFTEST_OUTPUT.md after this commit; if it does not show 0 failures, fix only make_dataset.py and re-run.
