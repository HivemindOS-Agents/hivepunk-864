# Self-test of json-sidecar-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-13T18:26:18Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49146754021
- Tested commit: 71c1f0793ef148b1592d453ee2a21b1208e36d57
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
PASS fail exit1 sidecar FAILED
PASS verify-record FAILED record verifies exit0
PASS compare-record sidecar presence differs exit1
PASS compare-record missing file exit2
PASS compare-record incomplete record exit2
PASS compare-record with --folder refused exit2
PASS compare+validate refused exit2
NOTE throwaway fixtures only; no network, fetch, upload or publish claimed
NOTE no real checklist folder was run or confirmed here
--- 0 failure(s) ---
~~~
