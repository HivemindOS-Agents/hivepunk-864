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
# look first: header, row count, value counts of low-cardinality columns
python3 app_check.py tools/herdr-5799-repro-checklist/data/ --inspect
# check a CSV, or a directory holding exactly one CSV
python3 app_check.py tools/herdr-5799-repro-checklist/data/
python3 app_check.py path/to/rows.csv --kind-col kind
python3 app_check.py path/to/rows.csv --facts 4 --require-5799 --json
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
* Passes only when checklist rows are exactly 15 (`--checklist N`
  overrides) and fact rows are at least 1 (`--facts N` demands an
  exact count). It also reports how many fact rows mention `5799`.
* `--require-5799` (off by default): every fact row must mention
  `5799`, otherwise a problem is reported.
* `--json`: print the result as one JSON object (exit codes unchanged).
* `--inspect`: print the header, row count, the auto-detected kind
  column and the value counts of every column with 20 or fewer
  distinct values, so the real kind values can be read off. No
  pass/fail on counts; exit 0, or 2 on a usage problem. Combine with
  `--json` for an object.
* Exit codes: 0 ok, 1 count or shape mismatch, 2 usage problem
  (missing path, zero or several CSVs in a directory, unknown kind
  column, unreadable CSV).

## Self-test record

* Host-recorded run for this folder: passed, 2026-12-13 09:02 UTC.
  Tail lines supplied to the step included `PASS --require-5799 flags
  fact row without 5799`, the fixture-only notes, and
  `--- 0 failure(s) ---`.
* `SELFTEST_OUTPUT.md` beside this README is written by the host
  runner after each commit; it is not hand-written here, since no
  run log is written as if run in this step.
* Run alone in this folder with: `python3 self_test.py` (no arguments,
  no network).

## Real-data --inspect record

Status: **not yet run on the real CSV in this step; kind column and
values are unconfirmed.** The closed folder's `data/` CSV was not
present in this isolated step and was not edited, read or published
here, so no detected kind column or values are claimed below.

To complete this record (read-only, from the repo root):

~~~
python3 tools/herdr5799-data-check/app_check.py tools/herdr-5799-repro-checklist/data/ --inspect
~~~

Then fill in, verbatim from its output:

* csv path and row count: TODO
* columns: TODO
* auto-detected kind column (`auto_kind_col`): TODO — unconfirmed
* kind-column value counts: TODO — unconfirmed
* options needed, if any (`--kind-col`, `--checklist-value`,
  `--fact-value`, `--facts N`): TODO

## What is untested

* The host-recorded self-test above is the authority for the fixture
  test; re-run `python3 self_test.py` alone in this folder to confirm
  the current commit.
* The real `tools/herdr-5799-repro-checklist/data/` CSV was not read,
  run, edited or published here, so its column names, its kind values
  and its fact-row count are unconfirmed. Use `--inspect`, then set
  `--kind-col`, `--checklist-value` and `--fact-value` to match.
* The closed folder's own `self_test.py` was not seen; copying this
  `app_check.py` there may not satisfy its expected interface.
* "Issue 5799 fact rows" has no stated expected count, so the default
  only requires at least one; use `--facts N` once the count is known.
* No fetch or publication is made or claimed; there is no Hugging Face
  upload step here. The tool only reads local CSV bytes.
