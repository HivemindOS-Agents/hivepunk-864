# Goal — mcp-duration-check

Checkable goal: `python3 self_test.py`, run from inside this folder with no network and no files from outside it, exits 0 and prints `--- 0 failure(s) ---`.

Current task (2026-12-03 keep-building step for opp-864-10): add a checked sample of MCP tool output so the duration-as-microsecond-integer check is verified against a file a maintainer could recognise, not only synthetic in-process data. Added sample_mcp_output.json and a self-test check that loads it from this folder and expects 1 DIFFERENT (duration 1500000) and 1 OK (elapsed '250ms'). Tool code in check_mcp_durations.py is unchanged this step; self_test.py gained the sample check.

Status this step: marked untested by me. I cannot run Python from where this is written, so I did not run self_test.py, wrote no SELFTEST_OUTPUT.md, and claim no pass. Previous runner evidence for this tool showed `--- 0 failure(s) ---` at 2026-12-03 00:52 UTC; HivemindOS writes SELFTEST_OUTPUT.md after this commit. Next checkable step: read the runner's SELFTEST_OUTPUT.md after this commit; if it does not show 0 failures, fix only check_mcp_durations.py (never self_test.py or the sample fixture) and re-run.
