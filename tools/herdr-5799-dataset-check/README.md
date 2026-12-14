# herdr-5799-dataset-check

Offline checker for `data/dataset.csv`, a 15-step repro checklist
plus fact rows about herdr issue 5799
(https://github.com/herdrdev/herdr/issues/5799).

## Verify

Run alone in this folder:

~~~
python3 self_test.py
~~~

And directly:

~~~
python3 app_check.py --json
python3 app_check.py --csv data/dataset.csv
~~~

`app_check.py` (stdlib only, no network) exits 0 only if:
- exactly 15 checklist rows, steps 1-15 in order;
- at least 1 fact row referencing herdr issue 5799;
- every row has claim_label FACT, DERIVED, or UNKNOWN;
- every row has a non-empty http(s) source_url.

Exit 1 = validation failure (JSON/text verdict lists errors),
2 = missing/unreadable CSV. See `ARTIFACTS.md` for the recorded
verification command.

## Untested / limits

Claims in the CSV are labelled in-file, not re-verified against
herdrdev/herdr upstream here; no network call is made. Dataset
contents were not altered by adding this checker, and nothing
is published by this tool.
Left for owner: review dataset claims before any publish step.
