# Self-test of card-claim-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-01T10:48:45Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/46630231561
- Tested commit: c7156c8a1f074b8c64f6e6dc9e84e96cdcee4843
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
[4] http://fake.invalid/boom -> UNKNOWN 500 | HTTP 500 Internal Server Error
PASS E -> UNKNOWN 500 (got UNKNOWN 500: HTTP 500 Internal Server Error)
FAIL [redacted] seen as IP literal
FAIL [redacted] seen as IP literal
PASS pipe in cell escaped
PASS csv has header + rows
PASS json round-trips
PASS CLI returns 0
PASS CLI wrote output
PASS CLI rejects non-list input with 2
PASS CLI rejects missing file with 2
--- 3 failure(s) ---
~~~
