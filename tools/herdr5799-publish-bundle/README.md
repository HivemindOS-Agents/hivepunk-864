# herdr5799-publish-check

Offline publish-readiness checker for the herdr-5799 dataset, in a
fresh folder. It does not touch the capped `herdr-5799-dataset-check`
or `herdr5799-publish-bundle` folders.

## What it does

Validates a supplied `dataset.csv` + `README.md` bundle and, on PASS,
writes a SHA-256 `manifest.json` for:

- target repo: `hivepunk-864-6951a40d/herdr-5799-dataset`
- target URL: https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset

Validation rules (all offline, no network/upload/token code):

1. Exactly 15 checklist rows with steps 1-15 in order.
2. Every row `claim_label` is one of `FACT`, `DERIVED`, `UNKNOWN`.
3. Every row `source_url` is `http://` or `https://`.
4. At least one `FACT` row whose `source_url` references herdr issue 5799.
5. `README.md` exists and is non-empty.

## Use

~~~sh
python3 publish_check.py --csv dataset.csv --readme README.md --out manifest.json
python3 publish_check.py --verify manifest.json --csv dataset.csv --readme README.md
python3 self_test.py
~~~

Exact CLI output on success:

~~~text
PASS manifest -> manifest.json target=https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset counts={'checklist_rows': 15, 'fact_rows': 1, 'fact_rows_5799': 1}
~~~

Exit codes: `0` PASS, `1` validation FAIL, `2` missing/unreadable,
`3` drift detected when verifying a manifest.

## Untested

- Untested from here: whether the Hugging Face URL is live, Hugging Face
  rendering of the dataset, and the actual contents of the capped
  folder's original `data/` (not present in this isolated step; the
  checker validates whatever CSV/README is supplied, by rule).
- Self-test uses temp fixtures only, makes no network call, and cannot
  confirm upstream herdr issue 5799 contents.

Left for owner: supply the original `dataset.csv` and `README.md`
unchanged, run the checker, then run the HivemindOS publish step and
verify the public URL resolves against the manifest hashes.
