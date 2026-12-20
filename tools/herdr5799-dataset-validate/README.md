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

- Fixture self-test: passed in the HivemindOS runner on 2026-12-20 (https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50575436886), 0 failures. No fix to validate.py was needed.
- Real dataset: NOT RUN / UNTESTED. `tools/herdr-5799-dataset/` is not present in this tool's folder or runner, so the validator could not be run against it in this step. To run it where the folder exists:

~~~
python3 validate.py ../herdr-5799-dataset
~~~

## Untested / unconfirmed

- The real dataset folder was not reachable; its columns are assumed from earlier manifest-audit samples, so the checks may need adjusting.
- Nothing is uploaded or published; no network use.
