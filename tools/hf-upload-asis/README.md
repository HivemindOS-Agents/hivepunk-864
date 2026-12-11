# hf-upload-asis

Upload a dataset folder **as-is** to `hivepunk-864-6951a40d/herdr-5799-dataset`,
and verify its live status afterwards. Stdlib only. It reads the source
folder byte-for-byte and sends those bytes unchanged; it never
regenerates, edits, or writes into the source.

## Use

~~~
python3 upload.py --source ../herdr-5799-repro-checklist                 # dry run (default)
HF_TOKEN=... python3 upload.py --source ../herdr-5799-repro-checklist --no-dry-run
python3 upload.py --source ../herdr-5799-repro-checklist --fetch-only --record-out record.json
python3 self_test.py
~~~

- The token is read **only** from `HF_TOKEN`. Never from the command line, a file, or logs.
- Without `--no-dry-run` and without `--fetch-only` it is a dry run: prints `path`, `bytes`, `sha256`, sends nothing.
- `--no-dry-run` without `HF_TOKEN` is refused exit 2 (nothing sent).
- `--fetch-only` sends no upload and needs no token. It collects the source as-is, GETs the live dataset URL, and records the observed HTTP status. `--fetch-only` together with `--no-dry-run` is refused exit 2.
- `--record-out PATH` writes the JSON record (repo, files with sha256, observed_http_status, fetched_live_url, publish_status, reason). A path inside or equal to `--source` is refused exit 2 before any fetch, so the source is never written into.
- The folder must be exactly `README.md` plus `data/`; missing/empty README, missing `data/`, or extra top-level entries are refused exit 2.
- `PUBLISHED` is recorded **only** when the observed fetch status is 2xx. 404, 5xx, or a fetch error stays `NOT PUBLISHED` with the observed status and reason; `fetched_live_url` stays `null` unless 2xx.

## Exit codes

- `0`: dry run OK, live upload with observed 2xx fetch, or fetch-only with observed 2xx.
- `1`: a live request failed, or the fetch was not 2xx (NOT PUBLISHED).
- `2`: refusal (missing token for a live run, bad source, record-out inside source, bad flag combination).

## What is untested

- **The live upload and any real live fetch are untested.** No real token existed here, no real request was sent, and no real live URL was fetched, so this step claims **no publication** and records no real HTTP status. A dry run is not a publication.
- The real `herdr-5799-repro-checklist` folder contents were not present in the isolated runner and were **not confirmed**; the self-test uses synthetic temp files (a 15-row CSV) and a local mock `http.server`.
- The self-test checks: dry-run listing/hashes, 2xx PUT+2xx fetch, 404 fetch, 500 fetch-only, 200 fetch-only with no PUT, missing-token refusal, bad-source refusal, `--record-out` JSON contents, record-out-inside-source refusal with nothing written, and byte-identical source snapshots after every run.
- The Hub commit payload shape (NDJSON header + base64 file lines) is **untested against the real Hub**; if the live API rejects it, treat the run as NOT PUBLISHED until a real 2xx is observed.
- This tool does not publish by itself. Publishing is done by the host publish play under `hivepunk-864-6951a40d/`; a real observed 2xx fetch is the only thing that makes the dataset published. Afterwards, `--fetch-only --record-out` records that observed status without touching the source.
