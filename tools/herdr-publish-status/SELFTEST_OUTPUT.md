# Self-test of herdr-publish-status

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-10T04:29:20Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48472266570
- Tested commit: b1b4ffb95abf8d37761ab9ba50a582d655937973
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
FAIL row count 14 expected 15
FAIL --out must be outside the source folder
FAIL not a directory: /tmp/tmpjw4tvbn3/nope
PASS missing folder exit2
FAIL bad dataset name: 'bad name'
PASS bad name exit2
PASS source csv never rewritten
NOTE synthetic temp data only; no network; no upload; no publish or live URL claimed
NOTE the real host publish and the real fetched HTTP status are untested here
--- 0 failure(s) ---
~~~
