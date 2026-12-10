# herdr-verify-unified

opportunity: none

One read-only verifier for the `herdr-5799-dataset` folder, combining the
build / status / gate style checks that previously needed separate runs.
Stdlib only. It uploads nothing, reads no token, makes no network call,
and never regenerates or edits the source folder.

## Use

~~~
python3 verify.py ../herdr-5799-repro-checklist
python3 verify.py ../herdr-5799-repro-checklist --out ../../status/verify.json
python3 verify.py ../herdr-5799-repro-checklist --observed-http 200 --out ../../status/verify.json
python3 self_test.py
~~~

Arguments:

- `folder` (positional): dataset folder to check as-is.
- `--name`: dataset name, default `herdr-5799-dataset`.
- `--observed-http N`: an HTTP status you observed elsewhere for the
  dataset page. This tool itself never fetches it.
- `--out PATH`: write the JSON record here. PATH must be **outside** the
  source folder; an inside-source path is refused before anything is written.

## What it checks

- `README.md` exists and is non-empty.
- `data/herdr_5799_repro_checklist.csv` exists, has exactly the columns
  `issue_number,repro_id,category,checklist_item,status`, and exactly
  15 data rows.
- It records each file's `path`, `bytes` and `sha256` (README.md plus
  files under `data/`).
- It runs three style checks in-file (build, status, gate), each reading
  the folder as-is independently, and compares them: `styles_agree` is
  true only if all three agree on failures, columns, rows, and every
  file's bytes/sha256. A disagreement fails verification even if no
  single style reported a failure.

## Publish status

The record's `publish_status` always starts as
`NOT PUBLISHED (no observed 2xx)` with `fetched_live_url: null`.
Only a supplied `--observed-http` in 200-299 sets a live URL and a
positive status; 404, 5xx, or no observed status stays NOT PUBLISHED.
No publish or live URL is claimed by a default run.

## ARTIFACTS.md record (artifacts.py)

`artifacts.py` renders an `ARTIFACTS.md` for dataset
`hivepunk-864-6951a40d/herdr-5799-dataset` from hashes supplied by the
caller (for example the JSON written by `verify.py --out`), with no
regeneration of the source CSV/README. It is read-only on its source:
it writes only to the caller-supplied `--out`, `--out` is required,
and when `--source` is given an `--out` inside (or equal to) that
source folder is refused with exit 2 before anything is written,
like `verify.py`. An `--out` inside `tools/herdr-5799-dataset/` is
refused with exit 2 even when `--source` is omitted (resolved-path
check). An `--out` equal to the manifest is also refused.

~~~
python3 verify.py ../herdr-5799-dataset --out ../status/verify.json
python3 artifacts.py --manifest ../status/verify.json --source ../herdr-5799-dataset --out ARTIFACTS.md
python3 artifacts.py --manifest ../status/verify.json --observed-http 404 --source ../herdr-5799-dataset --out ARTIFACTS.md
~~~

- `--manifest`: JSON list, or object with a `files` list, of
  `path`/`bytes`/`sha256` entries.
- `--observed-http N`: the status actually observed when fetching the
  live dataset URL elsewhere; this tool never fetches it.
- `--fetch-error TEXT`: recorded when the fetch failed.
- `--source DIR`: the source folder that must stay unchanged. When
  given, `--out` inside it is refused exit 2 (checked on resolved
  paths before any read/write). Strongly recommended on every run.
  The `tools/herdr-5799-dataset/` protection applies regardless.
- `--out PATH` (required): where to write ARTIFACTS.md, outside the
  source folder and not the manifest path.

The record always shows the expected URL
`https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`,
the observed status (or `none recorded`), `Fetched live URL: null`, and
`Publish status: NOT PUBLISHED` with the reason, unless the supplied
observed status is 2xx. Only a 2xx fetch counts as published.

## Exit codes

- `0`: folder verified as-is and all three styles agree.
- `1`: verification failed (README/CSV problem or style disagreement);
  no record is written.
- `2`: bad arguments: missing folder, bad dataset name, or `--out`
  inside the source folder. For `artifacts.py`, `2` means the manifest
  could not be read, `--out` is inside `--source`, `--out` is inside
  `tools/herdr-5799-dataset/`, or `--out` equals the manifest.

## Untested

- The real `tools/herdr-5799-dataset/` (and
  `tools/herdr-5799-repro-checklist/`) contents are not present in the
  isolated self-test runner, so their committed README, columns,
  15 rows, and hashes were **not confirmed** here; the self-test uses
  synthetic 15-row fixtures in a temp folder, including a synthetic
  `tools/herdr-5799-dataset/` tree for the protected-path check.
- No publish to Hugging Face and no live URL fetch were performed or
  confirmed in this step. Publishing as-is is only via the host publish
  play under `hivepunk-864-6951a40d/`; the observed HTTP status must be
  fetched there and supplied to these tools.
- `self_test.py` covers offline synthetic cases: valid 15-row folder,
  14-row rejection, wrong-column rejection, missing/empty README,
  output-inside-source refusal, missing folder, bad name, comparator
  mismatch (sha256 and rows), source unchanged, observed 404 vs 200,
  and ARTIFACTS.md rendering for none/404/error/200, including a
  byte-identical source snapshot (path/bytes/sha256/raw bytes of
  every file) before and after artifacts CLI runs, after refused
  in-source `--out` attempts, and for the protected
  `tools/herdr-5799-dataset/` path with and without `--source`.
  It has not been run by this agent; the HivemindOS runner's
  SELFTEST_OUTPUT.md is the only pass record.
- The three styles are replicated inside `verify.py`, not imported from
  sibling tools, so agreement here does not prove the external
  build/status/gate scripts (wherever they live) still match; run those
  separately if you need that cross-check.
- Browser rendering of `app/index.html` is untested here; the self-test
  checks its static files only.
