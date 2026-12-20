# herdr5799-dataset-validate

opportunity: none

Offline, stdlib-only validator for the herdr-5799 dataset folder.

## Use

~~~
python3 validate.py path/to/herdr-5799-dataset
python3 self_test.py
~~~

Checks: README.md non-empty; data/ has CSVs with `claim_label` and `source_url`; labels are FACT/DERIVED/UNKNOWN; URLs are http(s); exactly one FACT row mentioning 5799; 15 other (checklist) rows. Exit 0 valid, 1 invalid, 2 missing path.

## Run status

- Fixture self-test: passed in the HivemindOS runner on 2026-12-20 06:01 UTC (https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50588853815). Real output pasted verbatim below (runner output field, last lines). Exit confirmed by `--- 0 failure(s) ---`; no fix to validate.py was needed. self_test.py and fixtures were not edited.

~~~
PASS bad label
PASS bad url
PASS empty readme
PASS missing dir
PASS no csv
PASS missing column
NOTE fixtures only; real herdr-5799-dataset not checked
--- 0 failure(s) ---
~~~

- Real dataset: NOT RUN / UNTESTED. `tools/herdr-5799-dataset/` is not present in this tool's folder (`tools/herdr5799-dataset-validate/` contains only validate.py, self_test.py and this README), so validate.py could not be run against a local copy in this step. To run it where the folder exists:

~~~
python3 validate.py ../herdr-5799-dataset
~~~

## Untested / unconfirmed

- The real dataset folder was not reachable; its columns are assumed from earlier manifest-audit samples, so the checks may need adjusting.
- Nothing is uploaded or published; no network use.
