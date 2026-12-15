# herdr-5799-publish-prep

Offline preparation tool for publishing the herdr-5799 dataset to
`hivepunk-864-6951a40d/herdr-5799-dataset` on Hugging Face. Stdlib
only; no network calls, no upload, no token use. This tool only
prepares and verifies a local staging folder; publishing is a
separate step.

## What it does

`publish_prep.py` reads its own embedded copy of the dataset CSV
(`DATASET_CSV` in the script: 15 checklist rows steps 1-15 plus
fact rows, including at least one fact row whose `source_url`
contains `5799`), or a CSV supplied with `--csv`. It checks every
row has a `FACT`/`DERIVED`/`UNKNOWN` claim label and a non-empty
http(s) `source_url`, exactly 15 checklist rows in step order, and
at least one 5799 fact row. On success it writes a staging folder
with `dataset.csv` byte-for-byte unchanged, a Hugging Face
dataset-card `README.md` for the target repository, and
`manifest.json` containing SHA-256 hashes and row counts. It
refuses a non-empty staging folder and writes nothing on invalid
input.

## Verify an existing staging folder (`--verify`)

~~~
python3 publish_prep.py --verify staging --json
python3 publish_prep.py --verify staging
~~~

`--verify DIR` (default DIR is `staging` when the flag is given
with no value) writes nothing and exits non-zero on any drift:

- `dataset.csv` (at DIR root, or DIR/data/) must be byte-for-byte
  equal to the embedded `DATASET_CSV`;
- `manifest.json` SHA-256 for `dataset.csv` (and `README.md`,
  when recorded) must match the staged files, and manifest row
  counts must match counts recomputed from the staged CSV;
- the staged CSV must still pass the 15 checklist rows steps
  1-15 plus >=1 fact row with 5799 in `source_url`, every row
  FACT/DERIVED/UNKNOWN with an http(s) `source_url`;
- `README.md` must be present and name
  `hivepunk-864-6951a40d/herdr-5799-dataset` as a dataset card
  referencing `dataset.csv`.

Exit 0 = verified, 1 = drift/mismatch/validation failure,
2 = missing folder/file, unreadable input, or refused flag
combination (e.g. `--verify` with `--check-only`).

## Make a publish bundle (`make_publish_bundle.py`)

~~~
python3 make_publish_bundle.py --bundle publish-bundle --json
python3 publish_prep.py --verify publish-bundle --json
~~~

`make_publish_bundle.py` builds on `publish_prep.py`: it writes
`dataset.csv` (unchanged), the dataset-card `README.md`, and
`manifest.json`, then adds `publish_handoff.md` recording the
target repo `hivepunk-864-6951a40d/herdr-5799-dataset`, its URL
`https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`,
the bundle file list, row counts (15 checklist steps 1-15 plus
fact rows), and SHA-256 hashes. It then runs the same `--verify`
checks on the finished bundle and reports `verify_ok`. It refuses
a non-empty destination and writes nothing on invalid input.
No upload code, token step, or publish CLI is included;
publishing stays a separate Hugging Face publish play for the
owner using this bundle as-is.

## Make a publish-ready record (`publish_record.py`)

~~~
python3 make_publish_bundle.py --bundle publish-bundle --json
python3 publish_record.py --bundle publish-bundle --record publish-record --json
~~~

`publish_record.py` re-verifies the bundle (same `--verify`
checks), recomputes SHA-256 for `dataset.csv` and `README.md`,
and writes `publish_record.json` plus `PUBLISH_READY.md` into a
new/empty record folder. The record states
`ready_for_publish: true`, `published: false`, the target repo
`hivepunk-864-6951a40d/herdr-5799-dataset`, its URL
`https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset`,
row counts (15 checklist steps 1-15, fact rows incl. 5799), and
hashes. Exit 1 on a drifted bundle (writes nothing), exit 2 on a
missing bundle or non-empty record folder. No network, upload,
or token use; it does not publish.

## Run

Run alone in this folder:

~~~
python3 self_test.py
~~~

Prepare staging (default folder `staging/`):

~~~
python3 publish_prep.py --staging staging --json
python3 publish_prep.py --csv data/dataset.csv --staging staging2
python3 publish_prep.py --check-only --json
~~~

Exit 0 = valid/staged, 1 = validation failure, 2 = missing file
or refused staging folder.

See `ARTIFACTS.md` for the recorded verification entry.

## Untested / limits

Untested: whether the upstream herdr issue 5799 claims in the CSV
are still correct (labels are as recorded in-file, not re-verified
here), whether a dataset already exists at
`hivepunk-864-6951a40d/herdr-5799-dataset`, and how Hugging Face
renders the generated dataset card (HF rendering is untested
from here). No publish was performed by this step. Left for
owner: run the separate Hugging Face publish step/play using
the prepared, `--verify`-checked staging folder, publish bundle,
or publish record under `hivepunk-864-6951a40d/herdr-5799-dataset`.
