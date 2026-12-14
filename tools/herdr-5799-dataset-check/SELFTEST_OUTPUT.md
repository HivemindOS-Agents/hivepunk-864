# Self-test of herdr-5799-dataset-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-14T16:03:27Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49329593789
- Tested commit: 6a59d06eac773b2d04fbf65c6548800369540679
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
PASS fail missing source url
PASS fail steps out of order
PASS missing file exit2
PASS default path passes exit0
PASS temp zero-fact file exit1
NOTE fixtures only; no network call and nothing published
NOTE dataset claims about herdr issue 5799 are labelled in-CSV, not re-verified upstream here
--- 0 failure(s) ---
~~~
