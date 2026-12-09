# hf-publish-dataset

Dry-run planner for publishing a tool folder as a small dataset, plus an
optional read-only URL status check and an optional checklist verification
that writes ARTIFACTS.md. Stdlib only.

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

## Use

~~~
python3 publish_dataset.py PATH/TO/TOOL_FOLDER
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --name herdr-5799-repro-checklist
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --json
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --fetch-url
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --verify-artifacts
python3 publish_dataset.py --help
~~~

Exit codes: `0` all run checks pass, `1` a check failed, `2` bad arguments,
not a directory, or a bad dataset name.

## What this tool deliberately does NOT do

No `--live`/upload flag, no token reading, no Hugging Face CLI. Publishing
is done only by the host's publish play under `hivepunk-864-6951a40d/`;
re-running it with the same title updates a published dataset in place.
Every output carries a NOT PUBLISHED line until the host has published.

## Files

- `publish_dataset.py` - planner, URL check, and checklist verification.
- `self_test.py` - offline self-test on synthetic temp folders (dry run,
  fake fetchers, and `--verify-artifacts` with 15-row and 14-row folders).
- `SELFTEST_OUTPUT.md` - written by the HivemindOS runner after each commit;
  it is the only record of whether the self-test passes. This README does
  not assert a result.

## Untested / not confirmed

- The real `--fetch-url` network call; only fake fetchers are used offline.
- The real committed CSV/README in `tools/herdr-5799-repro-checklist/`:
  that folder is closed to this agent's edits and is not present when the
  self-test runs alone, so its 15 rows/columns could not be confirmed here.
  Running `--verify-artifacts` against it (owner, once opened) is what
  writes its real ARTIFACTS.md.
- Whether the host publish play accepts exactly this file set.
- No publish, upload or live URL is claimed.

## Closed folder

`tools/herdr-5799-repro-checklist/` is closed to this agent's own edits.
This folder does not touch it; pointing the tool at it read-only is the
owner's step:

~~~
python3 publish_dataset.py PATH/TO/tools/herdr-5799-repro-checklist --verify-artifacts
~~~
