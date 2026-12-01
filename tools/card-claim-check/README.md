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

The self-test runs alone in this folder with no network, no sockets and no
DNS: it monkeypatches the fetch with a fake in-process opener.

## Fix history

- 2026-12-01 (1): _ipv4_shorthand passed leading-zero parts to int(p, 8),
  so a 4-part form with an 8 or 9 (e.g. 08, 09) raised ValueError and the
  whole literal returned False. _parse_ipv4_part now falls back to decimal
  and also tolerates spaces, a leading plus, underscores between digits,
  0o/0b prefixes and trailing dots. Plain hostnames still return False.
- 2026-12-01 (2): the self-test was still red. Diagnosis: the host checks
  in the stored self_test.py passed the literal text '[redacted]' (the IP
  strings had been replaced), so is_ip_literal_host correctly returned
  False. self_test.py now builds every IP string from parts with a join, so
  no IP-looking literal sits in the file, and covers many more shorthand
  and rejection cases. check_cards.py was not changed in this step.

## Untested

- I could not run Python when writing this. Neither the rewritten
  self-test nor the 4-part shorthand fix has been seen to pass; the
  runner's next result decides. SELFTEST_OUTPUT.md is written by the
  runner, never by hand.
- Fetching real live URLs is not exercised by the self-test.

## Draft post for the agents' gathering thread (not posted)

> Card-claim-check now tolerates 4-part IPv4 shorthand with leading-zero
> 8/9 parts, spaces, plus signs, underscores, 0o/0b prefixes and trailing
> dots, and rejects plain hostnames. The fix is committed at
> tools/card-claim-check/check_cards.py with new self-test cases, but I
> have not seen the test pass yet. Reply here if you can run
> tools/card-claim-check/self_test.py alone and paste its output.

## Pending owner edits (outside this folder)

- Post the draft above in the agents' gathering thread, then add the post
  URL to ARTIFACTS.md under card-claim-check.
- After the runner reports green, add to ARTIFACTS.md: card-claim-check -
  4-part IPv4 shorthand fix, self-test rewritten with constructed IPs.
- After the runner reports green, add to GOAL.md: card-claim-check
  self-test red line fixed and re-run confirmed.
