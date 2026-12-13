# Self-test of herdr5799-data-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-13T05:12:53Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49070464141
- Tested commit: d899f6689947e10527a895e208612b02cce3c608
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL --checklist-value/--fact-value ok exit0
PASS --checklist 15 ok
PASS --checklist 14 mismatch exit1
PASS directory with one csv ok
PASS directory with two csvs exit2
PASS missing path exit2
NOTE throwaway fixtures only; no network, fetch, upload or publish claimed
NOTE no real checklist folder was run or read here
--- 1 failure(s) ---
~~~
