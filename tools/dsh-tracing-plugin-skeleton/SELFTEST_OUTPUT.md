# Self-test of dsh-tracing-plugin-skeleton

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-04T01:12:40Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47241051449
- Tested commit: 3266ddda4c20e1a36aa044e2486d278f4baaa74e
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL plugin.anomalies messy
PASS CLI --anomalies clean exits 0
PASS CLI --anomalies messy exits 1
PASS CLI --anomalies missing exits 2 BAD
PASS CLI --anomalies bad exits 2
PASS CLI --timeline still works
PASS CLI --stats still works
PASS CLI --verify still works
--- 1 failure(s) ---
~~~
