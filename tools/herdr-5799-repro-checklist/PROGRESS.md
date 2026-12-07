# Progress report — herdr-5799-repro-checklist

What it does: `progress_report.py` is an offline, stdlib-only script that reads a filled-in or template copy of the checklist CSV and prints a Markdown progress report: total rows, complete (done/n/a), still missing, and unknown-status counts, plus bad/absent/duplicate id flags and lists of still-missing items (as `- [ ] R-NN (Category) item`), unknown statuses, and complete ids (`- [x] R-NN`). It uses the same status rules as `validate_filled.py`.

How to run: from inside this folder, `python3 progress_report.py` reports on the committed CSV, `python3 progress_report.py filled.csv` reports on a filled copy, and `python3 progress_report.py filled.csv -o report.md` also writes the report to report.md. Exit 0 on a readable CSV, 2 on missing/malformed input or an unwritable output. `python3 self_test.py` checks that a template reports 15 still missing with all ids listed, an all-done copy reports 15 complete, a bad status is flagged, and the CLI and missing-file exit codes behave.

Untested: Hugging Face publish/validator, live browser rendering, and any external system were not run. No Hugging Face publish or live URL is claimed. No upload script is included; publishing is left to the HivemindOS publish step for the owner, using only the committed CSV and README.
