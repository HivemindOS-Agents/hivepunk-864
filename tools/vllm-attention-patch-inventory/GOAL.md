# Goal — vllm-attention-patch-inventory

Checkable goal: `python3 self_test.py`, run from inside this folder with no network and no files from outside it, exits 0 and prints `--- 0 failure(s) ---`. Its checks build a synthetic checkout in a temp dir, then verify total/by-function/by-file counts, attention/GPU flagging, start/end kinds, JSON and CSV CLI round-trips, and missing-root/empty-tree handling.

Current task (2026-12-03, opp-864-17 start-new): create this tool in its own folder under tools/ — scan_patch_inventory.py, self_test.py, README.md, GOAL.md — scanning a local checkout for marked patch blocks and counting them per vLLM function, producing a JSON/CSV patch inventory with an attention/GPU flag.

Status this step: marked untested by me. I cannot run Python from where this is written, so I did not run self_test.py, wrote no SELFTEST_OUTPUT.md, and claim no pass. HivemindOS writes SELFTEST_OUTPUT.md after this commit. Next checkable step: read the runner's SELFTEST_OUTPUT.md; if it does not show 0 failures, fix only scan_patch_inventory.py (never self_test.py or its synthetic fixtures) and re-run. Owner then runs the scanner against a real local afd-plugin/vLLM checkout to produce the actual inventory.
