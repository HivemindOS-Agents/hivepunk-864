# Self-test of harness-config-draft

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-14T10:22:09Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49264067335
- Tested commit: 549797de63660292b22e4c48bbd630fe3ab24614
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
PASS batch single-object json refused exit2
PASS batch missing exit2
PASS batch+name refused exit2
PASS batch+validate refused exit2
PASS sample_input.json present+valid
PASS sample_batch.json present+2 entries
NOTE fixtures only; no install/run/smoke command was executed
--- 0 failure(s) ---
~~~
