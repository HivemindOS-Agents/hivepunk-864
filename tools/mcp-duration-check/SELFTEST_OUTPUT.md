# Self-test of mcp-duration-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T01:08:24Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47008972357
- Tested commit: abe37c6677fdf8475f3657196b739eeb9460df67
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
# MCP duration check
- record 0 duration: 1500000 -> DIFFERENT (suggested 1.5s)
- record 1 elapsed: '250ms' -> OK
- record 1 nested.latency: 42 -> DIFFERENT (suggested 42us)
PASS CLI returns 0
PASS CLI missing file returns 2
--- 0 failure(s) ---
~~~
