# Self-test of herdr-5799-repro-checklist

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-07T12:53:12Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47824602949
- Tested commit: 02d2d0b023fc5e91ff1b2814dfe04f1b88e97eab
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL export bad status open 1
FAIL export bad status list
PASS export CLI stdout matches
PASS export CLI no args exits 0
PASS export CLI missing exits 2
PASS export CLI bad columns exits 2
PASS export CLI bad format exits 2
PASS CSV unchanged by export
NOTE Hugging Face publish and live browser rendering untested; no live URL claimed
--- 2 failure(s) ---
~~~
