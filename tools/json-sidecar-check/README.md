# json-sidecar-check

Runs a folder's `self_test.py` alone (no arguments, no network),
captures its stdout/stderr verbatim, and writes that record plus a
small JSON summary **outside** the tested folder — so a passing
record can be committed beside the code without the run mutating
the folder it tested. Stdlib only; it never edits the tested
folder, fetches, or publishes.

## Capture

~~~
python3 sidecar_capture.py --folder DIR --out OUT.txt [--json-out PATH|none]
~~~

* `OUT.txt` gets verdict, command, exit code, timestamps, the
  stdout SHA-256, and the verbatim stdout/stderr in fenced blocks.
* JSON sidecar defaults to `OUT.txt.json` with keys `verdict`,
  `exit_code`, `folder_changed_by_run`, `stdout_sha256`.
  Use `--json-out none` for no sidecar file (a `JSON_SUMMARY` line
  is still printed to stdout).
* Exit 0 only when the run passed (exit 0, folder unchanged);
  1 for FAILED / NOT CLEAN / TIMED OUT; 2 for refusals.
* Refusals: `--out` or the JSON sidecar inside or equal to the
  tested folder, or the folder has no `self_test.py`.

## Verify an existing record (new)

~~~
python3 sidecar_capture.py --folder DIR --verify-record OUT.txt
~~~

Re-runs the folder's `self_test.py` the same way, parses
`verdict` / `exit_code` / `stdout_sha256` from the recorded txt
(and the JSON sidecar `OUT.txt.json` if present), and prints
MATCH/MISMATCH per field. Writes nothing. Exit 0 = VERIFIED,
1 = a field mismatches the fresh run, 2 = missing/unparseable
record, missing folder test, or `--verify-record` combined with
`--out`/`--json-out`.

Note: stdout hashes can differ if a test prints timestamps or
paths that change between runs; verify then reports MISMATCH
honestly rather than passing.

## Self-test

~~~
python3 self_test.py
~~~

Fixture-only, offline, throwaway folders in a temp directory.
Covers capture pass/fail/NOT CLEAN, inside-folder refusals,
`--json-out none`, fence sizing, and (new) verify-record:
match exit 0, tampered verdict exit 1, `--out` combination and
missing/incomplete records exit 2, a FAILED record verifying
against a still-failing folder, and nothing written on verify.

## Untested here

Written in this step but not executed here; the host post-commit
run of `python3 self_test.py` in this folder is authoritative
(`SELFTEST_OUTPUT.md` is written by that runner, not by hand).
No real checklist folder was run, read or confirmed in this step,
and nothing was published.
