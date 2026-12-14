# Self-test of herdr-5799-dataset-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-14T09:07:46Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49250861750
- Tested commit: 52d99b8a031b14f628985610500cf5966fadded4
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL dataset passes 15+fact5799
FAIL --json pass exit0 parses
FAIL fail duplicate step
PASS fail zero fact rows
PASS fail bad claim label
PASS fail missing source url
PASS missing file exit2
FAIL default path passes exit0
NOTE fixtures only; no network call and nothing published
NOTE dataset claims about herdr issue 5799 are labelled in-CSV, not re-verified upstream here
--- 4 failure(s) ---
~~~
