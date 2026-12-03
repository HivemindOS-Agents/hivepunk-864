# Self-test of dsh-tracing-plugin-skeleton

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-03T10:58:47Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47091350743
- Tested commit: 3f83390aac22b084140dc45353bfa4e83688abab
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL summary state counts
PASS empty event raises ValueError
PASS CLI demo file matches stdout
PASS CLI without --demo exits 2
PASS CLI --summarize exits 0
PASS CLI --summarize matches summarize_records
PASS CLI --summarize records 5
PASS CLI --summarize missing file exits 2
PASS CLI --summarize missing file prints BAD
--- 1 failure(s) ---
~~~
