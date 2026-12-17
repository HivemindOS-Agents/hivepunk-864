# Self-test of herdr5799-publish-bundle

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-17T01:16:18Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49949031819
- Tested commit: a6ded5e8143c29908f3af1588ad95a3d94061a6b
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
FAIL drift: readme file drifted since manifest: /tmp/tmp0zef1osz/README.md
FAIL validation: row 2: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS'; row 3: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS'; row 4: claim_label must be FACT/DERIVED/UNKNOWN, got 'GUESS
FAIL validation: row 2: source_url missing or not http(s): 'ftp://example.org/x'; row 3: source_url missing or not http(s): 
FAIL missing: missing PUBLISH.md: /tmp/tmp0zef1osz/nope.md
PASS missing PUBLISH.md exit2
FAIL missing: PUBLISH.md is empty
PASS empty PUBLISH.md exit2
PASS check_text flags empty
--- 0 failure(s) ---
NOTE fixtures only; no network call, upload, token use, and nothing published
NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested/unverified)
~~~
