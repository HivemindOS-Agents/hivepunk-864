# Self-test of herdr-5799-repro-checklist

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-07T05:36:57Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47757544467
- Tested commit: f8b20b2ec4b089af1c162ceafe75b60ada80c263
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL preflight ready
FAIL preflight front matter ok
FAIL preflight no errors
FAIL preflight CLI exits 0
PASS progress bad status md flagged
PASS progress CLI exits 0 writes file
PASS progress CLI stdout matches
PASS progress CLI missing exits 2
PASS progress CLI bad columns exits 2
PASS CSV unchanged by progress
NOTE Hugging Face publish and live browser rendering untested; no live URL claimed
--- 5 failure(s) ---
~~~
