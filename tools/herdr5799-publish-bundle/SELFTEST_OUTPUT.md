# Self-test of herdr5799-publish-bundle

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-16T16:28:22Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49846307087
- Tested commit: be637738fcac0668b51c756e934da82290ef206b
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
FAIL drift: readme file drifted since manifest: /tmp/tmpq3n4mg2d/README.md
FAIL validation: row 2: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS'; row 3: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS'; row 4: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS
FAIL validation: row 2: source_url missing or not http(s): 'ftp://example.org/x'; row 3: source_url missing or not http(s): 
PASS missing csv exit2
FAIL missing: missing readme: /tmp/tmpq3n4mg2d/nope.md
PASS missing readme exit2
FAIL missing: missing manifest: /tmp/tmpq3n4mg2d/nope.json
PASS missing manifest verify exit2
--- 0 failure(s) ---
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested)
~~~
