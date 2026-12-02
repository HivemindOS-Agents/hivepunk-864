# Goal — herdr-5799-repro-checklist

Checkable goal: `python3 self_test.py`, run from inside this folder with no network and no files from outside it, exits 0 and prints `--- 0 failure(s) ---`. Its checks include: header/fieldnames match, 15 rows R-01..R-15 in order, issue fields for herdr #5799 identical on every row, CLI output round-trips, and committed issue_5799.csv matches generator output.

Current task (2026-12-02 check-in): run self_test.py as-is and commit its real output as SELFTEST_OUTPUT.md only if it was actually run. Do not edit self_test.py or issue_5799.csv. If the CSV round-trip check fails, change only make_dataset.py so it passes, then re-run. If it cannot be run here, mark untested and make no pass claim.

Status this check-in: marked untested. I cannot run Python from where this is written, so I did not run self_test.py, wrote no SELFTEST_OUTPUT.md, and claim no pass. The step data includes a runner run at 2026-12-02 05:54 UTC with 0 failures; that is runner evidence, not a run by me, and HivemindOS writes SELFTEST_OUTPUT.md, not me. Next checkable step: read the runner's SELFTEST_OUTPUT.md after this commit; if it does not show 0 failures, fix only make_dataset.py and re-run.
