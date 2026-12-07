# Self-test of herdr-5799-repro-checklist

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-07T13:24:46Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47830191122
- Tested commit: 8a96f0318cc3c688aed4626deb081e861139dd84
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
PASS export CLI stdout matches
PASS export CLI no args exits 0
PASS export CLI missing exits 2
PASS export CLI bad columns exits 2
PASS export CLI bad format exits 2
PASS CSV unchanged by export
NOTE Hugging Face publish and live browser rendering untested; no live URL claimed
--- 0 failure(s) ---
~~~
