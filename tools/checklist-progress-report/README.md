# checklist-progress-report

opportunity: none

Offline snapshot of a checklist CSV (issue_number, repro_id, category, checklist_item, status). Counts done/n/a as complete, missing/blank as open, and flags any other status as unknown (never counted as complete/open). Reports total/done/open/unknown, percent done, a per-category table and open ids.

## Use

~~~
python3 progress_snapshot.py                 # sample.csv, Markdown
python3 progress_snapshot.py path.csv --json
python3 progress_snapshot.py path.csv -o report.md
~~~

Exit 0 when a readable CSV is processed, 2 on missing/malformed input or unwritable output. Stdlib only, no network.

## Untested

- Nothing has been run except via the HivemindOS self-test runner; browser rendering and Hugging Face publish are not claimed and no live URL exists.
- Sample.csv is synthetic demo data, not the committed herdr checklist.
