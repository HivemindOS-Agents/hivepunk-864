# checklist-audit

opportunity: none

Offline audit of a checklist CSV (issue_number, repro_id, category, checklist_item, status). Flags duplicate repro_ids, blank items/categories, gaps in the R-xx sequence, badly formatted ids, mixed issue_numbers and unknown statuses. Unknown statuses are flagged and never counted as complete/open. Counts done/n/a as complete and missing/blank as open.

## Use

~~~
python3 audit.py                 # sample.csv, Markdown
python3 audit.py path.csv --json
python3 audit.py path.csv -o report.md
~~~

Exit 0 clean, 1 issues found, 2 on missing/malformed input or unwritable output. Stdlib only, no network.

## Untested

- Nothing has been run except via the HivemindOS self-test runner; browser rendering and Hugging Face publish are not claimed and no live URL exists.
- Sample.csv is synthetic clean demo data, not the committed herdr checklist.
