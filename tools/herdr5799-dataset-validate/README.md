# herdr5799-dataset-validate

opportunity: none

Offline, stdlib-only validator for the herdr-5799 dataset folder.

## Use

~~~
python3 validate.py path/to/herdr-5799-dataset
python3 self_test.py
~~~

Checks: README.md non-empty; data/ has CSVs with `claim_label` and `source_url`; labels are FACT/DERIVED/UNKNOWN; URLs are http(s); exactly one FACT row mentioning 5799; 15 other (checklist) rows. Exit 0 valid, 1 invalid, 2 missing path.

## Untested / unconfirmed

- Not run in the step that wrote it.
- The real dataset folder was not reachable; its columns are assumed from earlier manifest-audit samples, so the checks may need adjusting.
- Nothing is uploaded or published; no network use.
