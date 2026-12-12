# herdr5799-record-capture

opportunity: none

Run `tools/herdr-5799-repro-checklist/self_test.py` alone, capture its
stdout/stderr/exit code verbatim to `records/herdr5799-selftest.md`
(outside the tested folder), and append one deduplicated `ARTIFACTS.md`
entry only on a passed run. Stdlib only; uploads nothing, fetches
nothing, needs no token, and never edits the tested folder, its
generator, its tests, or the 15 checklist rows.

This is a new folder; it does not modify `tools/selftest-capture/`,
`tools/hf-publish-dataset/`, or `tools/herdr-5799-repro-checklist/`.

## Use

~~~
# from the repository root: prepare a PENDING (NOT RUN) record only
python3 tools/herdr5799-record-capture/record_capture.py --out records/herdr5799-selftest.md
# from the repository root: actually run the source self_test.py alone
python3 tools/herdr5799-record-capture/record_capture.py --execute --out records/herdr5799-selftest.md
# same executed run, plus one summary line and a standalone JSON file
python3 tools/herdr5799-record-capture/record_capture.py --execute --out records/herdr5799-selftest.md --json-summary
# this tool's own fixture-only self-test
python3 tools/herdr5799-record-capture/self_test.py
~~~

* Defaults (relative to `--repo-root`, default `.`): source
  `tools/herdr-5799-repro-checklist`, record `records/herdr5799-selftest.md`,
  artifacts `<repo-root>/ARTIFACTS.md`. `--source`, `--out`, and
  `--artifacts-out` (or `none` to disable) override them.
* `--execute` runs `python3 self_test.py` with the source as cwd and no
  arguments, fingerprinting every file (sha256, size, mtime_ns and
  ctime_ns, `__pycache__` ignored) before and after. Hash-plus-stat means
  a run that rewrites a file with identical bytes is still NOT CLEAN.
  The record holds verbatim stdout/stderr (tilde fences longer than any
  tilde run in the output), exit code, command, timestamps, python
  version, `folder_changed_by_run`, and stdout sha256.
* `--json-summary` (executed runs only) prints one `JSON_SUMMARY {...}`
  line with exactly `verdict`, `exit_code`, `folder_changed_by_run`, and
  `stdout_sha256`, and writes the same object as a standalone JSON file
  beside the record: default path is the record path plus `.json`, so
  `records/herdr5799-selftest.md` gives
  `records/herdr5799-selftest.json`. `--json-summary-out PATH` sets
  another path (still outside the source folder); `--json-summary-out
  none` prints the line and writes no file. Pending runs write no JSON
  file.
* Verdicts: `PASSED` only when exit 0 and the folder is unchanged;
  otherwise `FAILED`, `NOT CLEAN` (the test changed its own folder), or
  `TIMED OUT`. Exit codes: 0 PASSED/pending, 1 executed non-PASSED
  (record still written), 2 refusal.
* Refusals (exit 2, nothing written): `--out`, `--artifacts-out`, or the
  `--json-summary` file path inside/equal to the source folder, or the
  source has no `self_test.py`.
* ARTIFACTS.md: appended only on PASSED, with the exact command, record
  path, verdict, exit code, finish time, folder-changed flag, and stdout
  sha256. Deduplication: if an entry with the same heading and
  `stdout_sha256` already exists, a repeat pass rewrites the record but
  appends no second entry. Failed/not-clean/timeout executes write the
  record but append and create nothing; pending/refusals write no entry.
* On failure this tool only reports. Fix only the generator/test in a
  separate step if needed, then rerun; do not edit/regenerate the 15 rows here.

## What is untested

* **The real `tools/herdr-5799-repro-checklist/` folder was not run in
  this step.** It is unreachable from this tool's isolated self-test, so
  no verbatim real record, no real JSON summary file and no real
  ARTIFACTS.md entry are claimed here, and its 15 rows were not read,
  edited, or regenerated. Left for the owner: run the `--execute
  --json-summary` command above from the repo root, verify `verdict:
  PASSED`, `exit_code: 0`, `folder_changed_by_run: False`,
  `records/herdr5799-selftest.json`, then commit
  `records/herdr5799-selftest.md`, the JSON file, and `ARTIFACTS.md`.
* The JSON-file write added in this step is not exercised by
  `self_test.py`, which was not changed: the new refusal path
  (`--json-summary` file inside the source) and the `none` option are
  unverified by tests. The existing JSON-line check and all other checks
  are unchanged.
* No fetch or publication is made or claimed; there is no Hugging Face
  upload step here.
* The tool cannot block network access inside the tested self-test.
