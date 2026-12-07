# next_item.py — next still-missing item

Prints the first checklist row, in file order, whose status is
missing/blank — the single next repro item to tackle without
opening the full CSV. Use `--category NAME` to pick the first open
item in one category, `--json` for a machine-readable object, and
`-o PATH` to also write the result to a file. Rows marked done/n/a
are complete; rows with any other status are unknown, are never
returned as next, and are flagged on stderr. Offline, Python stdlib
only, no network.

## Usage

~~~
python3 next_item.py                                  # committed CSV
python3 next_item.py filled.csv                       # first open item
python3 next_item.py filled.csv --category Evidence
python3 next_item.py filled.csv --json -o next.json
~~~

Prints nothing when no item is open under the chosen filter.
Exits 0 on a readable CSV, 2 on a missing file, missing columns, a
category with no rows, or an unwritable output path. Status rules
match validate_filled.py, progress_report.py, status_table.py and
export_open.py.

## Untested

Covered by self_test.py (template, all-done, bad-status, category,
JSON, and CLI success/missing/bad-columns cases) when the
HivemindOS runner executes it; not run in this step. Hugging Face
publish and live browser rendering remain untested.
