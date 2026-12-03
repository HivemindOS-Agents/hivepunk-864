# Self-test of cyber-security-duplication-census

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-03T06:18:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47048973741
- Tested commit: 547a3155b7b5dcb031ba563ddaa4c670664c4b42
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL CSV empty census include_empty
PASS CLI --min-size 4 filters cluster
PASS CLI --top 0 shows no clusters
PASS CLI default skips empty
FAIL CLI --include-empty counts empty
PASS CLI --out exits 1 flagged
PASS CLI --out JSON parses
PASS CLI missing file exits 2
--- 2 failure(s) ---
~~~
