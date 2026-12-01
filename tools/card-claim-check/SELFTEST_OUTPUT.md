# Self-test of card-claim-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-01T14:03:52Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/46663040063
- Tested commit: ea67a0084bff671ebc70846cc65a68611dbe51d5
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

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
