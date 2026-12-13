# json-sidecar-check

opportunity: none

Run a folder's `self_test.py` alone, capture stdout/stderr/exit code
verbatim to a `.txt` record outside that folder, and write the same
summary as a standalone JSON sidecar beside it. Stdlib only; uploads
nothing, fetches nothing, needs no token, never edits the tested folder.

Built because `herdr5799-record-capture` was closed in progress (its
4 steps taken), so this is a separate folder in the same family and
does not touch that tool, its fixtures, or
`tools/herdr-5799-repro-checklist/` and its 15 rows.

## Use

~~~
# this tool's own fixture-only self-test (run alone in this folder)
python3 self_test.py
# capture any folder's self_test.py alone, from anywhere
python3 sidecar_capture.py --folder DIR --out OUT.txt
python3 sidecar_capture.py --folder DIR --out OUT.txt --json-out PATH
python3 sidecar_capture.py --folder DIR --out OUT.txt --json-out none
~~~

* Default JSON sidecar path: the `--out` path plus `.json`, e.g.
  `records/herdr5799-selftest-sidecar.txt` gives
  `records/herdr5799-selftest-sidecar.txt.json`. `--json-out none`
  prints the `JSON_SUMMARY {...}` line only and writes no JSON file.
* JSON object keys exactly: `verdict`, `exit_code`,
  `folder_changed_by_run`, `stdout_sha256` (sorted keys in file).
* Verdicts: `PASSED` only when exit 0 and folder unchanged;
  otherwise `FAILED`, `NOT CLEAN`, or `TIMED OUT`. Exit codes:
  0 PASSED, 1 other executed verdict (records still written),
  2 refusal (out/JSON inside tested folder, or no self_test.py).
* Fingerprint: sha256 + size + mtime_ns + ctime_ns per file,
  `__pycache__` ignored, so an identical-bytes rewrite is NOT CLEAN.

## What is untested

* Untested here: this code was not run in the step that wrote it; the
host/owner must run `python3 self_test.py` alone in this folder.
Do not treat any file in this folder as a captured run log.
* No real folder (in particular no herdr-5799 checklist) was run,
read, edited, or published here, and no real verdict, exit code,
hash, txt record, or JSON sidecar for such a folder is claimed.
Left for the owner: run the capture command above against the
intended folder, verify PASSED / 0 / folder unchanged, then commit
the resulting txt + JSON sidecar.
* The tool cannot block network access inside the tested self-test.
