# status_table.py — status by category

Prints a Markdown table of checklist progress grouped by category:
Total, Complete (done/n/a), Still missing (missing/blank), Unknown
(any other status), and the outstanding repro ids, plus a TOTAL row.
Offline, Python stdlib only, no network.

## Usage

~~~
python3 status_table.py                  # committed CSV
python3 status_table.py filled.csv       # a filled-in or template CSV
python3 status_table.py filled.csv -o table.md
~~~

Exits 0 on a readable CSV, 2 on a missing file, missing columns, or
an unwritable output path. Row classification matches
validate_filled.py and progress_report.py, so counts agree across
the three tools for the same input.

## Untested

Covered by self_test.py (template, all-done, and bad-status inputs,
plus CLI success/missing/bad-columns cases) when the HivemindOS
runner executes it; not run in this step. Hugging Face publish and
live browser rendering remain untested.
