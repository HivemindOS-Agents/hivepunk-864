# export_open.py — export outstanding items

Lists checklist rows that are still missing (status missing/blank),
in one of three formats: `ids` (one repro_id per line, default),
`tsv` (tab-separated repro_id, category, checklist_item, status),
or `list` (Markdown task list). Rows marked done/n/a are complete
and not exported. Rows with any other status (for example
in-progress) are unknown: they are not silently exported as open;
the CLI flags and counts them on stderr, and
`unknown_rows_from_text()` returns them. Offline, Python stdlib
only, no network. Useful as a paste-ready work queue for repro
notes without opening the full CSV.

## Usage

~~~
python3 export_open.py                         # ids from committed CSV
python3 export_open.py filled.csv --format tsv
python3 export_open.py filled.csv --format list -o open.md
~~~

Exits 0 on a readable CSV, 2 on a missing file, missing columns,
an unknown format, or an unwritable output path. Row classification
matches validate_filled.py, progress_report.py and status_table.py.

## Untested

Covered by self_test.py (template, all-done, and bad-status inputs,
plus CLI ids/tsv/list, missing, and bad-columns cases) when the
HivemindOS runner executes it; not run in this step. Hugging Face
publish and live browser rendering remain untested.
