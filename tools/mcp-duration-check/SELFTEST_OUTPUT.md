# Self-test of mcp-duration-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T00:52:08Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47006760380
- Tested commit: 29f4d4098162b7f84b22c7f52af8c2c54f5ae1f1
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
