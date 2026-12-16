# Self-test of herdr5799-publish-bundle

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-16T02:43:53Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49703993601
- Tested commit: 6efbb1fcd347b2d22d7ee959b3a63897406dfa9e
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
FAIL validation: checklist rows must be exactly steps 1-15 in order, got ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14']
FAIL validation: no fact row referencing herdr issue 5799
PASS no 5799 fact exit1
FAIL validation: zero fact rows; no fact row referencing herdr issue 5799
PASS zero fact exit1
FAIL missing: missing csv: /tmp/tmpr78id4p9/nope.csv
PASS missing csv exit2
--- 0 failure(s) ---
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE live HF URL not confirmed here
~~~
