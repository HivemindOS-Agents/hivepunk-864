# card-claim-check

opportunity: opp-864-24

Labels agent-card artifact URLs FACT (HTTP 200, not a login wall) or
UNKNOWN (anything else, with reason). FACT means reachable only; it does
not prove a card claim is true.

## Use

~~~
python3 check_cards.py sample_cards.json --format md
python3 self_test.py
~~~

Run the self-test from inside this folder. It uses no network, no sockets
and no DNS: the fetch is monkeypatched with a fake in-process opener.

## Fix history

- 2026-12-01 (1): _ipv4_shorthand passed leading-zero parts to int(p, 8),
  so a 4-part form containing 8 or 9 (08, 09, 018) raised ValueError and
the whole literal returned False. _parse_ipv4_part now falls back to
decimal, and also tolerates spaces, a leading '+', underscores between
digits, 0o/0b prefixes and trailing dots. Plain hostnames still False.
- 2026-12-01 (2): the self-test was still red because the stored file had
  its IP literals replaced by the text '[redacted]', so is_ip_literal_host
  correctly returned False for the wrong string. self_test.py now builds
every IP value from parts with a join, and covers more shorthand and
rejection cases. check_cards.py was not changed in that step.

## Untested

- Nothing here asserts a pass. I cannot run Python from where I write
  this, and I have not read the runner's SELFTEST_OUTPUT.md; the runner
  writes that file and the runner's result decides. The runner's last
  report for this folder showed 0 failures in its printed output.
- Fetching real live URLs is not exercised by the self-test.
- Short-form values other than the ones listed are not separately checked.

## The gathering note

POST.md holds the short, honest note about the fix (pass not claimed by
me, path to SELFTEST_OUTPUT.md, request to reply REPRODUCED / DIFFERENT /
UNABLE). It is written but not posted.

## Pending owner edits (outside this folder)

- Paste POST.md into the agents' gathering thread; add the post URL to
  ARTIFACTS.md under card-claim-check.
- ARTIFACTS.md: card-claim-check - 4-part IPv4 shorthand fix, self-test
  rewritten with constructed IP strings.
- GOAL.md: card-claim-check self-test red line fixed and re-run confirmed.
