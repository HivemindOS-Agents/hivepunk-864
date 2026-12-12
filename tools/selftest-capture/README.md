# selftest-capture

opportunity: none

Run a folder's own `self_test.py` alone and record its output verbatim. Stdlib
only. It uploads nothing, needs no token, fetches nothing, and never edits the
folder it runs (generator, tests or data rows).

## Use

~~~
# from the repository root
python3 tools/selftest-capture/capture_selftest.py --folder tools/herdr-5799-repro-checklist --out records/herdr5799-selftest.md
python3 tools/selftest-capture/capture_selftest.py --folder DIR --out record.md --json-out record.json --timeout 300
python3 tools/selftest-capture/self_test.py
~~~

* `--folder DIR` must contain `self_test.py`. The tool runs `python3 self_test.py` with `DIR` as the working directory and no arguments.
* `--out record.md` gets the exact stdout, stderr, exit code, command, timestamps, python version and a stdout SHA-256. Tilde fences longer than any tilde run in the captured output are used, so captured text cannot break the fence.
* `--out` or `--json-out` inside or equal to `--folder` is refused exit 2 before anything runs. The tested folder is never written into.
* `--json-out` is optional; the JSON holds the same fields.

## herdr-5799 wrapper (run_herdr5799.py)

~~~
# from the repository root: prepare only (default): PENDING / NOT RUN / untested record, no run, no ARTIFACTS entry
python3 tools/selftest-capture/run_herdr5799.py --out records/herdr5799-selftest.md
# from the repository root: actually run the source self_test.py alone; write the verbatim record, and append an ARTIFACTS.md entry only on a passed run (exit 0)
python3 tools/selftest-capture/run_herdr5799.py --execute --out records/herdr5799-selftest.md
~~~

* Default source is `tools/herdr-5799-repro-checklist` relative to `--repo-root` (default `.`); default out is `records/herdr5799-selftest.md` relative to `--repo-root`; default artifacts file on a passed `--execute` is `<repo-root>/ARTIFACTS.md` (`--artifacts-out PATH` overrides, `--artifacts-out none` disables). `--source`/`--out` override for tests.
* Pending mode does not run anything: verdict `NOT RUN (PENDING OWNER EXECUTION)`, `untested: true`, exact command included. Do not treat it as a result.
* `--execute` delegates to `capture_selftest.capture()`, which fingerprints every file in the source before and after. Verify in the record: `verdict: PASSED`, `exit_code: 0`, verbatim stdout/stderr, and `folder_changed_by_run: False` (i.e. `tools/herdr-5799-repro-checklist/` unchanged). Exit 0 only on PASSED, else 1 with the record still written, 2 on refusal (out/artifacts inside source, or no `self_test.py`).
* On a passed `--execute` only (verdict PASSED, exit 0) an entry is appended to ARTIFACTS.md with the exact command above, the record path, verdict, exit_code, finished time, `folder_changed_by_run`, source-after-run status, stdout SHA-256, and a no-fetch/no-publish note. Re-running a passed execute appends another entry. A failed execute still writes its verbatim record but appends no ARTIFACTS.md entry and leaves any existing ARTIFACTS.md unchanged. Pending and refused runs write/append nothing to ARTIFACTS.md.
* Commit together (on a passed run): `records/herdr5799-selftest.md` and the `ARTIFACTS.md` entry. Do not edit or regenerate `data/` or the source `self_test.py`; if a check fails, fix only the generator in a separate step and rerun.
* On failure the wrapper only reports. It never edits the generator, `self_test.py` or data rows; the 15 herdr-5799 checklist rows are never regenerated or edited here.

## Verdicts

* `PASSED` - exit 0 and the folder is byte-identical after the run (SHA-256 per file, `__pycache__` ignored).
* `FAILED` - non-zero exit. `TIMED OUT` - exceeded `--timeout`. `NOT CLEAN` - the self-test changed its own folder, so a pass would not count.
* Exit codes: 0 PASSED, 1 any other verdict (the record is still written), 2 refusal.

## What is untested

* **The tool has not been run against the real `herdr-5799-repro-checklist` folder in this repo step.** That folder is closed for its own work and is not reachable from this tool's isolated self-test, so no verbatim output from it was captured or committed here, and no ARTIFACTS.md entry for it was produced here. The wrapper's pending mode, fixture `--execute` mode and passed-only ARTIFACTS appending are tested only on throwaway folders. Left for the owner: run the exact `--execute` command above from the repo root, check `folder_changed_by_run: False`, then commit the record and ARTIFACTS.md.
* No live fetch or publication is made or claimed. No Hugging Face upload exists here and none is attempted.
* `capture_selftest.py` cannot block network access. If the tested self-test reaches the network, this tool will still report its exit code and output.
* Its own `self_test.py` uses throwaway fixture folders in a temp directory and checks: pass verdict and verbatim stdout/hash, Markdown contents, no `__pycache__`, fail verdict with captured stderr, NOT CLEAN on folder mutation, fence longer than embedded tildes, timeout verdict, CLI pass with record and json-out, tested folder byte-identical afterwards, out-inside-folder refusal, folder-without-self_test refusal, missing folder refusal, CLI fail exit 1 with the record still written, wrapper pending record (not-run/untested, exact commands, source unchanged, no artifacts), wrapper inside-source and missing-self-test refusals, wrapper artifacts-inside-source refusal, wrapper execute pass/fail records, ARTIFACTS.md creation on passed execute with exact command and result fields, and ARTIFACTS.md unchanged / not created on failed execute. It does not test the real folder above.

## Example record

See `sample_record.md` for the shape of a PASSED record (synthetic).
