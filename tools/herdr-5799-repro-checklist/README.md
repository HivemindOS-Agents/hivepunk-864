# herdr-5799-publish-prep

Offline preparation tool for publishing the herdr-5799 dataset to
`hivepunk-864-6951a40d/herdr-5799-dataset` on Hugging Face. Stdlib
only; no network calls, no upload, no token use. This tool only
prepares a local staging folder; publishing is a separate step.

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
here), and how Hugging Face renders the generated dataset card.
No publish was performed by this step. Left for owner: run the
separate Hugging Face publish step/play using the prepared
staging folder under `hivepunk-864-6951a40d/herdr-5799-dataset`.
