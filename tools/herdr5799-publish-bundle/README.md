# herdr5799-publish-bundle

opportunity: none

Offline preparation for publishing the herdr-5799 dataset as-is to
`hivepunk-864-6951a40d/herdr-5799-dataset`.

This tool was created in a fresh folder because
`tools/herdr-5799-dataset-check/` hit its step cap. It does not extend
that checker; it re-validates the same contract (15 checklist rows +
5799 fact row) and emits a hash manifest so drift from the original
`data/dataset.csv` and `README.md` is detectable before publication.
It contains no network, upload, token, or CLI-publish code.

## Use

~~~sh
python3 publish_bundle.py --csv ../herdr-5799-dataset-check/data/dataset.csv --readme ../herdr-5799-dataset-check/README.md --out manifest.json
python3 self_test.py
~~~

Exit codes: 0 = manifest written, 1 = validation failure,
2 = missing/unreadable file. The manifest records SHA-256 of both
files, row counts, `target_repo`, and `target_url`
(https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset).

## Public URL

Intended public dataset URL once the HivemindOS publish step runs:
https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset

## Untested

- Untested from here: whether that URL is live (not confirmed in this
  step), Hugging Face rendering of the dataset, and the exact contents
  of the capped folder's `data/` (not present in this isolated step;
  validation is by the stated 15-row/5799-row rule on whatever CSV is
  passed in).
- Self-test uses temp fixtures only and makes no network call.

Left for owner/publish step: run the publish play with the original
`data/` and `README.md` unchanged under the title above, then verify
the URL resolves and hashes match the manifest.
