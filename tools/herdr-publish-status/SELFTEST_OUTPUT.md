# Self-test of herdr-publish-status

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-11T17:58:28Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48842081367
- Tested commit: 40a9d2b48bd14d7ce3f63468517ecc93794b85c8
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
PASS packet cli exit0
PASS packet feeds verify_publish
PASS packet inside refused exit2
PASS packet bad rows exit1
PASS packet source unchanged
NOTE local mock server only; no real network, token, upload or publish claimed
NOTE real live HTTP status is untested here
--- 0 failure(s) ---
~~~
