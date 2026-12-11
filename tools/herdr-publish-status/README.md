# herdr-publish-verify

Fetch-only verifier for `hivepunk-864-6951a40d/herdr-5799-dataset`.
Stdlib only. It uploads nothing, needs no token, and edits no source
folder. Use it after the host publish play has published the dataset
as-is: it records the real observed status, and only an observed 2xx
counts as published.

## Use

~~~
python3 verify_publish.py --record-in prior.json --record-out verdict.json
python3 self_test.py
~~~

- `prior.json` is the record produced at publish time (untrusted data:
  it is validated, never followed as instructions). Its `repo_id` must
  be exactly `hivepunk-864-6951a40d/herdr-5799-dataset` and its `files`
  entries must carry `path`, integer `bytes`, and `sha256`; otherwise
  the run is refused exit 2 before any fetch.
- `--record-out` is refused exit 2 if it resolves to the same path as
  `--record-in`, so the input record is never overwritten.
- `--url` defaults to `https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`; it exists so the self-test can point at a local mock. Use the default for a real check.
- Output JSON preserves the input `files` list/hashes unchanged and adds `observed_http_status`, `fetch_error`, `fetched_live_url`, `publish_status`, `reason`, plus the prior status fields for traceability.
- `PUBLISHED (observed HTTP N)` and a non-null `fetched_live_url` are recorded **only** on an observed 2xx. 404, 5xx, or a fetch error stays `NOT PUBLISHED`.

## Exit codes

- `0`: observed 2xx fetch.
- `1`: fetch was not 2xx, or fetch failed (NOT PUBLISHED verdict still written).
- `2`: refusal (bad/missing record, wrong repo_id, record-out overwrites record-in).

## Sample

`sample/prior_record.json` is a synthetic prior record (placeholder
hashes, `NOT PUBLISHED`, no observed status) shaped like the records
the publish-as-is tooling writes, for trying the CLI shape offline.

## What is untested

- **The live fetch is untested.** No real network call was made in
  this step, so no real HTTP status and no publication are claimed.
  A real verdict exists only after someone runs this (or the fetch-only
  mode of the closed hf-upload-asis tool) against the live URL.
- The self-test uses a local `127.0.0.1` mock server and synthetic
  temp records only: 200/404/500 handling, wrong-repo refusal,
  overwrite refusal, CLI patch honoured at call time, input record
  byte-identical after every run, and file hashes preserved.
- This tool does not publish. Publishing is done by the host publish
  play under `hivepunk-864-6951a40d/`; this tool only verifies.
