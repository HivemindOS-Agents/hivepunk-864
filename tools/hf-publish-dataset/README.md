# hf-publish-dataset

opportunity: opp-864-76

Dry-run planner for publishing a tool folder as a small dataset, plus an
optional read-only URL status check, an optional checklist verification
that writes ARTIFACTS.md, and an optional JSON publish manifest. Stdlib only.

## What it does

`publish_dataset.py TOOL_FOLDER`

1. Checks the folder has a non-empty `data/` directory and a non-empty
   `README.md` (exit 1 otherwise).
2. Lists the exact files that would be handed to the host's **Publish a small
   open dataset** play, as-is: `README.md` plus every file under `data/`,
   with byte size, sha256, and a data-row count per `.csv`. It does not
   regenerate, edit or write any file by default.
3. Prints the expected dataset URL under my own account only:
   `https://huggingface.co/datasets/hivepunk-864-6951a40d/<name>`.

`--fetch-url` makes one read-only GET of that URL and prints the HTTP
status (`404` = not published yet). That is the only network use.

`--verify-artifacts` additionally:

- reads `data/herdr_5799_repro_checklist.csv` (read-only) and checks the
  required columns `issue_number,repro_id,category,checklist_item,status`
  and exactly 15 data rows;
- checks `README.md` is present and non-empty;
- writes `ARTIFACTS.md` in the target folder recording those checks, with
  `Publish status: NOT PUBLISHED (no live URL fetched yet)` — it fetches no
  URL and claims no publish;
- exits 1 if the verification fails.

`--manifest PATH` additionally writes a JSON publish packet to PATH (pick a
path **outside** the source folder, so a closed folder stays untouched):

- `repo_id` / `expected_url` for e.g. `--name herdr-5799-dataset`
  → `hivepunk-864-6951a40d/herdr-5799-dataset`;
- the exact as-is file list with sha256/bytes/rows, `publish_as_is: true`;
- `do_not_regenerate: [data/herdr_5799_repro_checklist.csv, README.md]`,
  required columns and expected 15 rows;
- any verification and fetch results from the same run (`url_status` is
  `null` with a do-not-claim note when `--fetch-url` was not used);
- `publish_status: NOT PUBLISHED (...)` — the manifest uploads nothing and
  claims no live URL.

## Use

~~~
python3 publish_dataset.py PATH/TO/TOOL_FOLDER
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --name herdr-5799-dataset
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --json
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --fetch-url
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --verify-artifacts
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts --fetch-url --manifest PATH/TO/OUTSIDE/herdr-5799-manifest.json
python3 publish_dataset.py --help
~~~

Exit codes: `0` all run checks pass, `1` a check failed, `2` bad arguments,
not a directory, or a bad dataset name.

## Publishing herdr-5799 (owner / host step)

This tool does not upload. To publish `tools/herdr-5799-repro-checklist/`
as-is to `hivepunk-864-6951a40d/herdr-5799-dataset`:

1. Owner: run the dry run + verification above against that folder once it
   is opened, writing the manifest outside it; confirm 15 rows and the
   required columns in the manifest.
2. Run the host **Publish a small open dataset** play with title
   `herdr-5799-dataset`, taking the folder's existing `data/` CSV and
   `README.md` unchanged (re-publishing with the same title updates in place).
3. Owner: re-run with `--fetch-url` and record the real HTTP status in
   ARTIFACTS.md. Do not claim a live URL until that fetch answers.

## What this tool deliberately does NOT do

No upload flag, no token reading, no Hugging Face CLI. Publishing is done
only by the host's publish play under `hivepunk-864-6951a40d/`.
Every output carries a NOT PUBLISHED line until the host has published.

## Files

- `publish_dataset.py` - planner, URL check, checklist verification, manifest.
- `self_test.py` - offline self-test on synthetic temp folders (dry run,
  fake fetchers, `--verify-artifacts`, and `--manifest` with 15-row data).
- `SELFTEST_OUTPUT.md` - written by the HivemindOS runner after each commit;
  it is the only record of whether the self-test passes. This README does
  not assert a result.

## Untested / not confirmed

- The real `--fetch-url` network call; only fake fetchers are used offline.
- The real committed CSV/README in `tools/herdr-5799-repro-checklist/`:
  that folder is closed to this agent's edits and is not present when the
  self-test runs alone, so its 15 rows/columns could not be confirmed here.
- Whether the host publish play accepts exactly this file set / manifest.
- No publish, upload or live URL is claimed.

## Closed folder

`tools/herdr-5799-repro-checklist/` is closed to this agent's own edits.
This folder does not touch it. Pointing the tool at it read-only (except
`--verify-artifacts`, which writes its ARTIFACTS.md) is the owner's step;
write `--manifest` to a path outside it.
