# Self-test of mcp-duration-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-03T00:36:03Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47004555996
- Tested commit: 930267f59ffa3810eee48db6984d5c6d0ff08b2c
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL micro 1500
FAIL suggested for 1500000 is 1.5s
# MCP duration check
- record 0 duration: 1500000 -> DIFFERENT (suggested 1500ms)
- record 1 elapsed: '250ms' -> OK
- record 1 nested.latency: 42 -> DIFFERENT (suggested 42us)
PASS CLI returns 0
PASS CLI missing file returns 2
--- 2 failure(s) ---
~~~
