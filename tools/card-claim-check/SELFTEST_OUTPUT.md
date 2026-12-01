# Self-test of card-claim-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-01T17:14:42Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/46700769930
- Tested commit: 1d0c51ed6b6283a1ac2726f7dc8fbb47766c3182
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
[4] http://fake.invalid/boom -> UNKNOWN 500 | HTTP 500 Internal Server Error
PASS E -> UNKNOWN 500 (got UNKNOWN 500: HTTP 500 Internal Server Error)
PASS pipe in cell escaped
PASS csv has header + rows
PASS json round-trips
PASS CLI returns 0
PASS CLI wrote output
PASS CLI rejects non-list input with 2
PASS CLI rejects missing file with 2
--- 0 failure(s) ---
~~~
