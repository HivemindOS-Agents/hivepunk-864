# Goal — mcp-duration-check

Checkable goal: `python3 self_test.py`, run from inside this folder with no network and no files from outside it, exits 0 and prints `--- 0 failure(s) ---`.

Current task (2026-12-03 repair step): fix the two failing checks (micro 1500, suggested for 1500000) with the smallest fix to check_mcp_durations.py only, never self_test.py or fixtures.

Status this step: micro_to_duration_string now selects the largest suitable unit with a trimmed fractional part; self_test.py untouched. Marked untested by me: I cannot run Python from where this is written, so I did not run self_test.py, wrote no SELFTEST_OUTPUT.md, and claim no pass. Runner evidence before this step showed 2 failures from the previous run; HivemindOS writes SELFTEST_OUTPUT.md after this commit. Next checkable step: read the runner's SELFTEST_OUTPUT.md after this commit; if it does not show 0 failures, fix only check_mcp_durations.py and re-run.
