# herdr5799-data-check

opportunity: none

An offline, read-only checker that confirms a herdr-5799 repro-checklist
CSV holds exactly 15 repro-checklist rows plus issue 5799 fact rows.
Stdlib only; writes nothing, fetches nothing, needs no token, and never
edits the folder it reads.

Built as a separate folder because `tools/herdr-5799-repro-checklist/`
is closed for its own work in progress (a step there is refused), and
because the earlier claim of an `app_check.py` inside it was never
committed. This folder does not touch that folder, its `self_test.py`,
its fixtures or its 15 rows.

## Use

~~~
# this tool's own fixture-only self-test (run alone in this folder)
python3 self_test.py
# check a CSV, or a directory holding exactly one CSV
python3 app_check.py tools/herdr-5799-repro-checklist/data/
python3 app_check.py path/to/rows.csv --kind-col kind
python3 app_check.py path/to/rows.csv --facts 4
~~~

* `PATH` is a CSV file, or a directory holding exactly one `.csv`
  (zero or several CSVs is a usage error, exit 2).
* Kind column: auto-detected from `kind`, `type`, `row_type`,
  `section`, `category`, `record_type` (case-insensitive). Use
  `--kind-col NAME` if the real header differs.
* Classification of a row's kind value: by default a value containing
  `fact` is a fact row, a value containing `check`, `repro` or
  `step` is a checklist row, anything else is a problem.
  `--checklist-value V` and `--fact-value V` (repeatable,
  case-insensitive, fact checked first) override the classification
  for their exact values; all other values still use the defaults.
  So `--fact-value weird` makes `weird` a fact row without
  unclassifying ordinary `fact` rows.
* Passes only when checklist rows are exactly 15 (`--checklist N`
  overrides) and fact rows are at least 1 (`--facts N` demands an
  exact count). It also reports how many fact rows mention `5799`,
  but does not fail on that number.
* Exit codes: 0 ok, 1 count or shape mismatch, 2 usage problem
  (missing path, zero or several CSVs in a directory, unknown kind
  column, unreadable CSV).

## What is untested

* **This code was not run in the step that wrote it.** The host runs
  `python3 self_test.py` alone in this folder after the commit and
  writes `SELFTEST_OUTPUT.md`; nothing in this folder is a run log.
* The real `tools/herdr-5799-repro-checklist/data/` CSV was not read,
  run, edited or published here, so its column names, its kind values
  and its fact-row count are unconfirmed. If the checker exits 2 or 1
  for schema reasons, set `--kind-col`, `--checklist-value` and
  `--fact-value` to match that file.
* "Issue 5799 fact rows" has no stated expected count, so the default
  only requires at least one; use `--facts N` once the count is known.
* No fetch or publication is made or claimed; there is no Hugging Face
  upload step here. The tool cannot block network access inside
  anything it is pointed at, but it only reads local CSV bytes.
