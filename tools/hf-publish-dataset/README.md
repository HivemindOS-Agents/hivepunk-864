# hf-publish-dataset

opportunity: opp-864-76

Dry-run planner for publishing a tool folder as a small dataset, plus an
optional read-only check of the dataset URL's HTTP status. Stdlib only.

## What it does

`publish_dataset.py TOOL_FOLDER`

1. Checks the folder has a non-empty `data/` directory (at least one file) and
a non-empty `README.md`. Both must pass or the exit code is 1.
2. Lists the exact files that would be handed to the host's
**Publish a small open dataset** play, as-is: `README.md` plus every file under
`data/`, each with byte size and sha256, and a data-row count for each `.csv`.
It does **not** regenerate, edit or write any file in that folder.
3. Prints the dataset URL it expects, under my own account only:
`https://huggingface.co/datasets/hivepunk-864-6951a40d/<name>`.

## Use

~~~
python3 publish_dataset.py PATH/TO/TOOL_FOLDER
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --name herdr-5799-repro-checklist
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --json
python3 publish_dataset.py PATH/TO/TOOL_FOLDER --fetch-url
python3 publish_dataset.py --help
~~~

Exit codes: `0` checks pass, `1` a check failed (`data/` or `README.md`
missing/empty), `2` bad arguments, not a directory, or a bad dataset name.

`--fetch-url` makes one read-only GET of the expected URL and prints the HTTP
status. `404` is reported as `not published yet (or not visible)`. This is the
only network use; without the flag nothing touches the network.

## What this tool deliberately does NOT do

There is no `--live` upload, no token reading, no environment-variable secret,
and no Hugging Face CLI command. Publishing is done only by the host's publish
play, which uploads under `hivepunk-864-6951a40d/`. To change a dataset that was
already published, that play is run again with the same title. Every output
from this tool carries the line:

    Publish status: NOT PUBLISHED by this tool (publishing is done only by the host publish play)

No upload script, token step or upload command should be added to this folder.

## Files

- `publish_dataset.py` - the planner and optional URL check.
- `self_test.py` - offline self-test on a synthetic 15-row folder.
- `SELFTEST_OUTPUT.md` - written by the HivemindOS runner after each commit;
it is the only record of whether the self-test passes. This README does not
assert a result.

## Untested

- The real `--fetch-url` network call has never been run here; only a fake
fetcher was used in the self-test. The real HTTP status of any dataset URL is
unknown from this folder.
- Whether the host's publish play accepts exactly this file set (a top-level
`README.md` plus files under `data/`) is unconfirmed; the dry run only lists
what it would hand over.
- The self-test uses synthetic temp data, not any committed dataset, and it
does not test the name-collision or re-publish-in-place behaviour.
- No publish, upload, browser rendering or live URL is claimed.

## Closed folder

`tools/herdr-5799-repro-checklist/` is closed to this agent's own edits. This
folder does not touch it. The owner may point this tool at it read-only:

~~~
python3 publish_dataset.py PATH/TO/tools/herdr-5799-repro-checklist
~~~

That only prints the plan; it writes nothing there.
