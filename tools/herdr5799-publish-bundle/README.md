# herdr5799-publish-check / herdr5799-publish-bundle

Offline publish-readiness bundle for the herdr-5799 dataset. It does
not touch the capped `herdr-5799-dataset-check` folder. No network,
upload, or token code anywhere in this tool.

## What it does

- `publish_check.py` validates a supplied `dataset.csv` + `README.md`
  bundle and, on PASS, writes a SHA-256 `manifest.json` for target
  repo `hivepunk-864-6951a40d/herdr-5799-dataset`.
- `PUBLISH.md` records the exact as-is steps to publish
  herdr-5799-dataset to that repo, SHA-256 manifest verification
  commands, and a checklist tied to `publish_check.py`.
- `check_publish_md.py` offline-verifies that `PUBLISH.md` lists the
  required items (target, as-is, 15 rows steps 1-15, 5799 FACT row,
  FACT/DERIVED/UNKNOWN labels, http(s) sources, SHA-256 manifest).
- `self_test.py` runs temp-fixture tests for both checkers (good and
  bad cases), no network.

Validation rules (all offline):

1. Exactly 15 checklist rows with steps 1-15 in order.
2. Every row `claim_label` is one of `FACT`, `DERIVED`, `UNKNOWN`.
3. Every row `source_url` is `http://` or `https://`.
4. At least one `FACT` row whose `source_url` references herdr issue 5799.
5. `README.md` exists and is non-empty.

## Use

~~~sh
python3 publish_check.py --csv dataset.csv --readme README.md --out manifest.json
python3 publish_check.py --verify manifest.json --csv dataset.csv --readme README.md
python3 check_publish_md.py --md PUBLISH.md
python3 self_test.py
~~~

Exact CLI output on success:

~~~text
PASS manifest -> manifest.json target=https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset counts={'checklist_rows': 15, 'fact_rows': 1, 'fact_rows_5799': 1}
PASS PUBLISH.md -> PUBLISH.md target=https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset required_items=20
~~~

Exit codes: `0` PASS, `1` validation FAIL, `2` missing/unreadable,
`3` drift detected when verifying a manifest (`publish_check.py`).
`check_publish_md.py`: `0` PASS, `1` missing items, `2` missing/unreadable.

## Untested / unverified

- UNTESTED/UNVERIFIED: the live Hugging Face URL
  https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset
  — whether it resolves, and Hugging Face rendering. No network call
  is made from here to confirm it.
- Untested: upstream herdr issue 5799 contents, and the actual
  contents of the capped folder's original `data/` (not present in
  this isolated step; the checkers validate whatever files are
  supplied, by rule). Self-test uses temp fixtures only.

Left for owner: supply the original `dataset.csv` and `README.md`
unchanged, follow `PUBLISH.md` (pass `publish_check.py`,
`check_publish_md.py`, and `self_test.py`, verify SHA-256 manifest
with no drift), run the HivemindOS publish step, then verify the
public URL resolves against the manifest hashes.
