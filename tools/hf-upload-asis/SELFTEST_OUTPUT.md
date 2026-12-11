# Self-test of hf-upload-asis

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-11T09:24:21Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48753698335
- Tested commit: 7c9bd90c4a7fac3461f8770db306970dc5326419
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL cli fetch-only exit0
FAIL record-out json
PASS record_inside_source helper
PASS record-out inside source exit2
PASS record refusal source identical
PASS fetch-only+live refused exit2
PASS missing README refused exit2
NOTE synthetic temp files and local mock server only; no real network, token, upload or publish claimed
NOTE real source folder and real live HTTP status are untested here
--- 2 failure(s) ---
~~~
