# checklist-diff

Offline diff for two checklist CSVs with columns `issue_number, repro_id, category, checklist_item, status`, keyed by `repro_id`. Reports added, removed and changed ids (per-field old/new), `status_transitions` (`R-xx: old -> new`), and `transition_counts` tallied by transition. Stdlib only, no network.

## Use

~~~
python3 checklist_diff.py sample_a.csv sample_b.csv
python3 checklist_diff.py OLD.csv NEW.csv --json
python3 checklist_diff.py OLD.csv NEW.csv --md -o diff.md
python3 checklist_diff.py OLD.csv NEW.csv --status-only --json
python3 checklist_diff.py OLD.csv NEW.csv --category Repro --json
python3 checklist_diff.py --help
~~~

- `--status-only` restricts changed detection to the `status` field.
- `--category NAME` (or `--category=NAME`) restricts added/removed/changed to rows whose old or new category equals NAME; counts in the header are then the filtered counts, and JSON echoes `category_filter`.
- Exit 0 identical (within filter), 1 differences found, 2 unreadable/malformed input (missing file, missing column, duplicate or blank `repro_id`, unwritable output, bad argument).
- `sample_a.csv` / `sample_b.csv` differ by one removed (R-03), one added (R-06) and two changed (R-01 status, R-04 category).

## Untested

- Nothing has been run except via the HivemindOS self-test runner (`self_test.py`); it is marked untested until that runner passes.
- No publish, browser rendering or live URL is claimed.
- Sample data is synthetic demo data, not the committed herdr checklist.
