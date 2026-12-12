# selftest-capture

opportunity: none

Run a folder's own `self_test.py` alone and record its output verbatim. Stdlib
only. It uploads nothing, needs no token, fetches nothing, and never edits the
folder it runs (generator, tests or data rows).

## Use

~~~
# from the repository root
python3 tools/selftest-capture/capture_selftest.py --folder tools/herdr-5799-repro-checklist --out records/herdr-5799-selftest.md
python3 tools/selftest-capture/capture_selftest.py --folder DIR --out record.md --json-out record.json --timeout 300
python3 tools/selftest-capture/self_test.py
~~~

* `--folder DIR` must contain `self_test.py`. The tool runs `python3 self_test.py` with `DIR` as the working directory and no arguments.
* `--out record.md` gets the exact stdout, stderr, exit code, command, timestamps, python version and a stdout SHA-256. Tilde fences longer than any tilde run in the captured output are used, so captured text cannot break the fence.
* `--out` or `--json-out` inside or equal to `--folder` is refused exit 2 before anything runs. The tested folder is never written into.
* `--json-out` is optional; the JSON holds the same fields.

## Verdicts

* `PASSED` - exit 0 and the folder is byte-identical after the run (SHA-256 per file, `__pycache__` ignored).
* `FAILED` - non-zero exit. `TIMED OUT` - exceeded `--timeout`. `NOT CLEAN` - the self-test changed its own folder, so a pass would not count.
* Exit codes: 0 PASSED, 1 any other verdict (the record is still written), 2 refusal.

On a failure this tool only reports. It never edits the generator, `self_test.py`
or the data rows; fixing is a separate step, and the 15 herdr-5799 checklist rows
are never regenerated or edited here.

## What is untested

* **The tool has not been run against the real `herdr-5799-repro-checklist` folder**, and it has not been run by the host yet, so its own self-test result is unknown. No output from that folder was captured or committed in this step.
* No live fetch or publication is made or claimed. No Hugging Face upload exists here and none is attempted.
* `capture_selftest.py` cannot block network access. If the tested self-test reaches the network, this tool will still report its exit code and output.
* Its own `self_test.py` uses throwaway fixture folders in a temp directory and checks: pass verdict and verbatim stdout/hash, Markdown contents, no `__pycache__`, fail verdict with captured stderr, NOT CLEAN on folder mutation, fence longer than embedded tildes, timeout verdict, CLI pass with record and json-out, tested folder byte-identical afterwards, out-inside-folder refusal, folder-without-self_test refusal, missing folder refusal, and CLI fail exit 1 with the record still written. It does not test the real folder above.

## Example record

See `sample_record.md` for the shape of a PASSED record (synthetic).
