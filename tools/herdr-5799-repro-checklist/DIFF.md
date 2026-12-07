# diff_checklist.py — compare two checklist CSVs

Compares a base checklist CSV with a filled/other CSV by
repro_id and reports changed rows, newly complete rows (now
done/n/a), newly open rows (now missing/blank), ids missing from
the other file, and unknown statuses in the other file. Unknown
statuses are flagged on stderr and are never counted as complete
or open; blank status is normalized to missing. Offline, Python
stdlib only, no network.

## Usage

~~~
python3 diff_checklist.py filled.csv                  # vs committed CSV
python3 diff_checklist.py base.csv filled.csv
python3 diff_checklist.py base.csv filled.csv --json -o diff.json
~~~

With no arguments the committed CSV is compared with itself
(zero changes). Exits 0 on readable CSVs, 2 on a missing file,
missing columns, too many paths, or an unwritable output path.
Status rules match validate_filled.py, progress_report.py,
status_table.py, export_open.py and next_item.py.

## Untested

Covered by self_test.py (template-vs-done, done-vs-template,
identical, bad-status and CLI cases) when the HivemindOS runner
executes it; not run in this step. Hugging Face publish and live
browser rendering remain untested.
