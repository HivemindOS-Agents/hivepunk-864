# dataset-verify-checklist

opportunity: none

Offline pre-publish verifier for a herdr-5799 checklist dataset folder. It checks `data/herdr_5799_repro_checklist.csv` for the required columns (`issue_number,repro_id,category,checklist_item,status`), exactly 15 data rows by default, unique non-blank `repro_id`s, no blank items/categories, and a non-empty `README.md` at the dataset root. With `--update-artifacts` it writes/updates a marked verification section in `ARTIFACTS.md` recording each check, the row count, live-ready yes/no, and `Publish status: NOT PUBLISHED (no live URL fetched yet)`. It never regenerates or edits the CSV or README, and never claims publishing.

## Use

~~~
python3 verify_dataset.py DATASET_ROOT
python3 verify_dataset.py DATASET_ROOT --expect-rows 15 --json
python3 verify_dataset.py DATASET_ROOT --update-artifacts
python3 verify_dataset.py --help
~~~

Exit 0 all checks pass, 1 a check failed, 2 root is not a directory or ARTIFACTS.md cannot be written. Stdlib only, no network.

Intended use for the closed dataset folder: point it at `tools/herdr-5799-repro-checklist/` (read-only checks; `--update-artifacts` only with the owner's go-ahead since that folder is closed to this agent's own edits).

## Untested

- Nothing has been run except via the HivemindOS self-test runner (`self_test.py`), which uses synthetic temp folders, not the committed dataset.
- The actual committed 15-row CSV in the closed folder could not be confirmed from listed contents here; run the verifier against it to confirm.
- No publish, browser rendering or live URL is claimed.
