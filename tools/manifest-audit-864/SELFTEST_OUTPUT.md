# Self-test of manifest-audit-864

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-17T03:39:05Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49969335823
- Tested commit: 127a3c52649178e7f329f8c189ab166e4c70c3b3
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
FAIL drift: readme sha256 drift: manifest=9ae43f2c522e8fa2e651fb4772d753882d9a8babe05961e405e7fe1fc5273cb9 actual=8ff88919a6004572b4249e0f72b28ed9945e61bdd0e2e7d79ddb9c5b1248674f
FAIL validation: target_repo mismatch: 'example/other'
FAIL validation: count mismatch checklist_rows: manifest=14 actual=15
FAIL missing: missing csv: /tmp/tmpbe5hj_v5/nope.csv
PASS missing manifest exit2
FAIL missing: unreadable manifest: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
PASS unreadable manifest exit2
FAIL validation: no FACT row referencing 5799
PASS no 5799 FACT exit1
--- 0 failure(s) ---
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested/unverified)
~~~
