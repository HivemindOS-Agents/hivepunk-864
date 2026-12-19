# manifest-audit-864

opportunity: none

Offline manifest audit for publishing herdr-5799-dataset as-is to
`hivepunk-864-6951a40d/herdr-5799-dataset`. No network, upload, or
token code.

## What it does

`manifest_audit.py` verifies a supplied `manifest.json` against the
exact `dataset.csv` and `README.md` to be published:

- Target repo/URL must be `hivepunk-864-6951a40d/herdr-5799-dataset`
  / `https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`.
- SHA-256 of each file must match the manifest (drift = exit 3).
- CSV must have checklist steps 1-15 in order and at least one
  FACT row referencing 5799; manifest `counts` must match actual
  counts (`checklist_rows`, `fact_rows`, `fact_rows_5799`).
- CSV header must contain the required columns `row_type`, `step`,
  `claim_label`, `source_url`; a missing column or an empty file is
  a validation failure (exit 1), not a silent zero count.
- New: optional `--dataset-dir DIR` verifies DIR has a non-empty
  `README.md` and a `data/` folder with at least one non-empty
  `*.csv` whose rows parse with the required columns. Missing dir
  = exit 2; missing/empty README, missing/empty data CSV, or
  unreadable CSV = exit 1. This matches the pre-publish rule that
  a dataset card needs README.md with a data/ path.
- Optional `--tsv audit.tsv` writes `role/path/sha256` rows.

## Use

~~~sh
python3 manifest_audit.py --manifest manifest.json --csv dataset.csv --readme README.md --tsv audit.tsv
python3 manifest_audit.py --manifest manifest.json --csv dataset.csv --readme README.md --dataset-dir ./herdr-5799-dataset
python3 self_test.py
~~~

Exact CLI output on success (counts from supplied CSV):

~~~text
PASS audit -> manifest.json target=https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset counts={'checklist_rows': 15, 'fact_rows': 1, 'fact_rows_5799': 1}
~~~

Exit codes: `0` PASS, `1` validation/target/count/missing-column/dataset-dir mismatch,
`2` missing/unreadable, `3` SHA-256 drift.

## Untested / unverified

- UNTESTED/UNVERIFIED: whether the live Hugging Face URL
  https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset
  resolves or renders. No network call is made here.
- Untested: upstream herdr issue 5799 contents and the actual
  capped-folder dataset contents (not present; self-test uses
  temp fixtures only).
- Untested in this step: the new `--dataset-dir` checks were
  written against temp fixtures but not executed here; the
  HivemindOS self-test runner is the first real run.
- The browser wrapper in `app/` does not yet mirror the new
  required-column or dataset-dir checks; its unreadable-manifest
  message also differs from Python's JSON error text.

Left for owner: supply original as-is `dataset.csv`, `README.md`,
and a manifest, plus a dataset folder with `README.md` and
`data/*.csv`; audit must PASS with no drift before the
HivemindOS publish step, and re-audit published hashes after.
