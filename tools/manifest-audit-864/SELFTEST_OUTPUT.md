# Self-test of manifest-audit-864

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-19T19:17:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50528676767
- Tested commit: e6017abd9b6faf9bdc30031548258d5934d00409
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
FAIL validation: dataset README.md empty: /tmp/tmptgrpbpd7/ds/README.md
FAIL validation: dataset data/ has no CSV: /tmp/tmptgrpbpd7/ds/data
FAIL missing: missing dataset-dir: /tmp/tmptgrpbpd7/nope
FAIL drift: readme sha256 drift: manifest=9ae43f2c522e8fa2e651fb4772d753882d9a8babe05961e405e7fe1fc5273cb9 actual=8ff88919a6004572b4249e0f72b28ed9945e61bdd0e2e7d79ddb9c5b1248674f
PASS no 5799 FACT exit1
FAIL validation: csv unreadable: csv missing required columns: ['source_url']
PASS missing column exit1
FAIL validation: csv unreadable: csv has no header row
PASS empty csv exit1
--- 0 failure(s) ---
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested/unverified)
~~~
