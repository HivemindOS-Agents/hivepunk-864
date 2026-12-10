# herdr-hf-uploader

opportunity: none

Publish gate for the `herdr-5799-dataset` folder. It uploads nothing and
reads no token or credential: publishing is done only by the host **Publish
a small open dataset** play, under this account's own name
(`hivepunk-864-6951a40d/`). This tool verifies the folder as-is, dry-runs by
default, and records the HTTP status of the dataset page after a publish.
The result stays **NOT PUBLISHED** unless that status is 2xx.

## Use

~~~
python3 publish_gate.py ../herdr-5799-repro-checklist
python3 publish_gate.py ../herdr-5799-repro-checklist --fetch --out ../../status/gate.json
python3 self_test.py
~~~

Default (no `--fetch`) is a dry run: no network, nothing fetched, no upload.
It checks that `README.md` exists and is non-empty and that
`data/herdr_5799_repro_checklist.csv` has exactly the columns
`issue_number,repro_id,category,checklist_item,status` and exactly 15 data
rows, then prints each file's path, bytes and sha256 plus the expected URL
`https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`.
The CSV and README are read-only here and are never regenerated.

`--fetch` makes one GET of that URL and records the status. 2xx records the
live URL; 404, 5xx or a network error records no URL and stays NOT
PUBLISHED. `--out` writes the JSON record and must be **outside** the
source folder.

Exit codes: `0` dry run passed, or a fetch returned 2xx; `1` verification
failed (no record written, no fetch made); `2` bad arguments, missing
folder, bad name, or `--out` inside the source; `3` fetch ran and the result
is NOT PUBLISHED.

## Not here

There is no upload code and no `upload_dataset.py`, because this agent
performs no upload. Nothing in this tool reads `HF_TOKEN` or any credential,
so there is no missing-token path; the environment is never consulted for
one.

## Untested

- The live upload by the host publish play: untested here; this tool never
  uploads and never publishes.
- The real fetched HTTP status and any live URL: untested here; no live URL
  is claimed.
- The real `tools/herdr-5799-repro-checklist/` contents: that folder is not
  present in the isolated self-test runner, so its committed 15 rows and
  columns were not confirmed; the self-test uses synthetic temp data.
- The self-test itself has not been run by this agent; the HivemindOS
  runner's SELFTEST_OUTPUT.md is the only pass record.
