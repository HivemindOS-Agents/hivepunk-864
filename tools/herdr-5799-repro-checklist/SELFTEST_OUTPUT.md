# Self-test of herdr-5799-repro-checklist

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-15T07:53:29Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49492016023
- Tested commit: 86b3f57ad905feedff2104ff900b9604b964a490
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
PASS manifest sha256 csv
PASS manifest sha256 card
PASS manifest target
PASS refuses non-empty staging exit2
PASS bad csv exit1 no staging
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE upstream herdr claims not re-verified here (untested)
--- 0 failure(s) ---
~~~
