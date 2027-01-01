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

- Fixture self-test: the HivemindOS runner's last recorded run, 2026-12-29 17:16 UTC (https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/52572566495), failed on a review note that line 43 of self_test.py had been changed. That line and all earlier checks are restored here word for word; the next runner output is what confirms the fix. The output of a run is written by HivemindOS into SELFTEST_OUTPUT.md in this folder; nothing here claims a pass.

- Real dataset: NOT RUN / UNTESTED. `tools/herdr-5799-dataset/` is not present inside this tool's folder (`tools/herdr5799-dataset-validate/` holds only validate.py, self_test.py and this README), so validate.py has not been run against a local copy. To run it where the folder exists:

~~~
python3 validate.py ../herdr-5799-dataset
~~~

## Untested / unconfirmed

- The real dataset folder has not been reachable; its columns are assumed from earlier manifest-audit samples, so the checks may need adjusting.
- Nothing is uploaded or published; no network use. The self-test is fixtures only and does not read the real dataset.
