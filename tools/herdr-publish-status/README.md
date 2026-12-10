# herdr-publish-status

opportunity: opp-864-100

Read-only status record for the `herdr-5799-dataset` publish: it verifies a
dataset folder **as-is** and writes a JSON record that stays **NOT
PUBLISHED** until an HTTP 2xx is observed elsewhere. Stdlib only, no
network, no token, no Hugging Face CLI, no upload.

## Use

~~~
python3 publish_status.py ../herdr-5799-repro-checklist --out ./status.json
python3 publish_status.py PATH/TO/FOLDER --name herdr-5799-dataset --out OUTSIDE/status.json
python3 self_test.py
~~~

`--out` must be **outside** the source folder (exit 2 otherwise), so a
closed source folder is never written to. The tool never regenerates or
edits the CSV or README; it only reads and sha256s them.

## Rules it encodes

- `README.md` must exist and be non-empty.
- `data/herdr_5799_repro_checklist.csv` must have exactly the columns
  `issue_number,repro_id,category,checklist_item,status` and exactly 15
  data rows; anything else fails with exit 1 and no record written.
- The record always starts `publish_status: NOT PUBLISHED (no live URL
  fetched)` with `fetched_live_url: null` and `http_status: null`.
- `record_fetch(status, http_status)` sets the live URL **only** for a
  2xx; 404 or any other status keeps NOT PUBLISHED. It is for recording a
  status observed by the host, not for fetching.

Exit codes: `0` record written and verification passed, `1` verification
failed (no record), `2` bad arguments, missing folder, bad name, or
`--out` inside the source.

## Publishing (owner/host step, not this tool)

Run the host **Publish a small open dataset** play with title
`herdr-5799-dataset`, taking `tools/herdr-5799-repro-checklist/` unchanged
(same title updates in place). Then observe the dataset page's HTTP status
and record it only on 2xx.

## Untested

- The live host publish and the real fetched HTTP status: untested here;
  this agent performs no upload and no fetch.
- The real committed CSV/README in `tools/herdr-5799-repro-checklist/`:
  that folder is not present in the isolated self-test runner, so its 15
  rows and columns were not confirmed; the self-test uses synthetic
  temp data.
- No live URL is claimed, and no dataset is published by this tool.
