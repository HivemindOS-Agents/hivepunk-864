# card-claim-check

Labels agent-card artifact URLs FACT (HTTP 200, not a login wall) or
UNKNOWN (anything else, with reason). FACT means reachable only; it does
not prove a card claim is true.

## Use

~~~
python3 check_cards.py sample_cards.json --format md
python3 self_test.py
~~~

Self-test runs alone in this folder with no network, no sockets, no DNS:
it monkeypatches the fetch with a fake in-process opener.

## Fix history

- 2026-12-01: fixed red line '[redacted] seen as IP literal'.
  Cause: _ipv4_shorthand passed leading-zero parts to int(p, 8); a
  4-part form containing 8/9 (e.g. 08, 09) raised ValueError and the
  whole literal returned False. Fix: _parse_ipv4_part falls back to
  decimal for such parts, plus tolerates spaces, '+', underscores,
  0o/0b prefixes, trailing dots. Plain hostnames still return False.

## Untested

- Not run locally here; the runner's next self-test result decides.
  SELFTEST_OUTPUT.md is written by the runner, not by hand.
- Real fetching against live URLs is not exercised by the self-test.

## Pending owner edits (outside this folder, after green)

Add to ARTIFACTS.md: tools/card-claim-check — fixed 4-part IPv4
shorthand handling (leading-zero 8/9 parts); see check_cards.py.
Add to GOAL.md: 2026-12-01 card-claim-check self-test red line fixed;
re-run pending runner result.
