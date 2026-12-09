# Usage: hf-publish-dataset

For `herdr-5799-dataset` under `hivepunk-864-6951a40d/`.
Dry-run planner only: uploads nothing, uses no token and no
Hugging Face CLI. Publishing is only by the host's "Publish a
small open dataset" play, files as-is, same title updates in place.

## Basic dry run

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset
~~~

Checks non-empty README.md and data/, lists files as-is with
sizes and sha256, prints expected dataset URL. Writes nothing.

## --verify-artifacts

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts
~~~

Checks data/herdr_5799_repro_checklist.csv has columns
`issue_number,repro_id,category,checklist_item,status` and
exactly 15 data rows, and README.md is non-empty. Writes
ARTIFACTS.md in TOOL_FOLDER. CSV/README are read-only, never
regenerated. Without a fetched live URL it records
`Publish status: NOT PUBLISHED (no live URL fetched yet)`.

## --fetch-url

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --fetch-url
~~~

One read-only GET of the expected URL, records HTTP status.
A live URL is recorded only after an HTTP 2xx fetch in that
same run. On 404, other status, or error, no live URL is
claimed and status stays NOT PUBLISHED. With
--verify-artifacts, ARTIFACTS.md gets fetched URL/status only on 2xx.

## --manifest

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts --fetch-url --manifest manifest.json
~~~

Writes JSON publish packet to PATH (outside TOOL_FOLDER).
Names `hivepunk-864-6951a40d/herdr-5799-dataset`, lists
README.md and data/ as-is with sha256, bytes, CSV row counts,
plus verification/fetch from that run. `fetched_live_url` is
set only when that run's --fetch-url answered HTTP 2xx;
otherwise null and packet says NOT PUBLISHED.

## Untested

- The live upload is untested: this tool never uploads, and no publish by the host play is confirmed here. In short: live upload is untested.
- The real closed-folder run is untested here: run against tools/herdr-5799-repro-checklist/ once opened, after a host publish, to record real fetch status. Its committed 15-row CSV/README could not be confirmed from this folder.
- No live URL is claimed in this document.
