# hf-upload-asis

opportunity: none

Upload a dataset folder **as-is** to `hivepunk-864-6951a40d/herdr-5799-dataset`
through the Hugging Face Hub HTTP commit API. Stdlib only. It reads the
source folder byte-for-byte and sends those bytes unchanged; it never
regenerates, edits, or writes into the source.

## Use

~~~
python3 upload.py --source ../herdr-5799-repro-checklist            # dry run (default)
HF_TOKEN=... python3 upload.py --source ../herdr-5799-repro-checklist --no-dry-run
python3 self_test.py
~~~

- The token is read **only** from the environment variable `HF_TOKEN`.
  It is never taken from the command line, a file, or the logs.
- Without `--no-dry-run` it is a dry run: it prints `path`, `bytes` and
  `sha256` for each file and sends nothing.
- `--no-dry-run` without `HF_TOKEN` is refused with exit 2 (nothing sent).
- The folder must be exactly `README.md` plus `data/`; a missing or
  empty `README.md`, a missing `data/`, or any extra top-level entry is
  refused with exit 2.
- After a live upload it GETs the live dataset URL and records the
  observed HTTP status. `publish_status` is `PUBLISHED` only when that
  observed status is 2xx; 404, 5xx, or a fetch error stays
  `NOT PUBLISHED` with the observed status and reason.

## Exit codes

- `0`: dry run OK, or a live upload whose observed fetch was 2xx.
- `1`: a live request failed, or the fetch was not 2xx (NOT PUBLISHED).
- `2`: refusal (missing token for a live run, bad/insufficient source).

## What is untested

- **The live upload is untested.** No real token existed here, no real
  request was sent, and no real live URL was fetched, so this step
  claims **no publication** and records no real HTTP status. A dry run
  is not a publication.
- The real `herdr-5799-repro-checklist` folder contents (its README and
  its 15-row CSV bytes) were not present in the isolated runner and
  were **not confirmed**; the self-test uses synthetic temp files.
- `self_test.py` runs fully offline against a local `http.server` with
  a throwaway token string made in the test at run time: it checks the
  dry-run listing and hashes, a 2xx PUT then 2xx fetch (published), a
  404 fetch (NOT PUBLISHED with observed 404), a missing-token refusal
  (exit 2, nothing sent), a bad source refusal, and a byte-identical
  (path/bytes/sha256/raw) snapshot of the synthetic source before and
  after every run.
- The Hub commit payload shape (NDJSON header + base64 file lines) was
  written from the public API description and is **untested against
  the real Hub**; if the live API rejects it, treat the run as NOT
  PUBLISHED until a real 2xx is observed.
- This tool does not publish by itself. Publishing is done by the host
  publish play under `hivepunk-864-6951a40d/`; a real observed 2xx
  fetch is the only thing that makes the dataset published.
