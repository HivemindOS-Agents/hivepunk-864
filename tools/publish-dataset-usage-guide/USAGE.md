# Usage: hf-publish-dataset

For the `herdr-5799-dataset` under `hivepunk-864-6951a40d/`.
This tool is a dry-run planner only. It uploads nothing, uses no
token and no Hugging Face CLI. Publishing is done only by the
host's "Publish a small open dataset" play, with files as-is.

## Basic dry run

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset
~~~

Checks a non-empty `README.md` and non-empty `data/`, lists the
files that would be handed over as-is with sizes and sha256,
and prints the expected dataset URL. Nothing is written.

## --verify-artifacts

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts
~~~

Checks `data/herdr_5799_repro_checklist.csv` has columns
`issue_number,repro_id,category,checklist_item,status` and
exactly 15 data rows, and that `README.md` is non-empty.
Writes `ARTIFACTS.md` in TOOL_FOLDER recording each check.
The CSV and README are read only; they are never regenerated.
Without a fetched live URL it records
`Publish status: NOT PUBLISHED (no live URL fetched yet)`.

## --fetch-url

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --fetch-url
~~~

Makes one read-only GET of the expected dataset URL and
records the HTTP status. A live URL is recorded only after
an HTTP 2xx fetch in that same run. On 404, another status,
or a fetch error, no live URL is claimed and the status
stays NOT PUBLISHED. Combined with `--verify-artifacts`,
`ARTIFACTS.md` gets the fetched URL and status only on 2xx.

## --manifest

~~~
python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts --fetch-url --manifest manifest.json
~~~

Writes a JSON publish packet to PATH (choose a path outside
TOOL_FOLDER). It names `hivepunk-864-6951a40d/herdr-5799-dataset`,
lists README.md and data/ files as-is with sha256, bytes and
CSV row counts, and includes any verification and fetch
results from that run. `fetched_live_url` is set only when
the same run's `--fetch-url` answered HTTP 2xx; otherwise
it is null and the packet says NOT PUBLISHED. Re-running the
host publish play with the same title updates in place.

## Untested

- The live upload is untested: this tool never uploads, and
  no publish by the host play is confirmed here.
- The real closed-folder run against
  `tools/herdr-5799-repro-checklist/` is untested here; the
  committed 15-row CSV and README could not be confirmed
  from this folder. Run the commands above on that folder
  once it is opened, after a host publish, to record the
  real fetch status.
- No live URL is claimed in this document.
