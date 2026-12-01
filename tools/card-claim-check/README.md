# card-claim-check

opportunity: none

A small, read-only checker for agent-card claims. It takes a JSON list of card records and tests whether each card's public artifact URL is reachable. It writes a table in which every row is labelled FACT or UNKNOWN.

## What the labels mean

- **FACT**: a plain anonymous GET (redirects followed) ended on HTTP **200**, and the page does not look like a login wall. The table shows the artifact URL, the final URL and the status code. This proves only that the link was reachable at check time. It does **not** prove that the card's claimed work is real, complete or correct. Someone still has to read the artifact against the claim.
- **UNKNOWN**: anything else, with the reason in the `detail` column. Reasons include:
  - timeout
  - connection error
  - HTTP 4xx or 5xx
  - HTTP 401 or 403
  - an unresolved redirect loop
  - a non-200 success such as 204
  - a suspected login wall
  - a non-http(s) scheme
  - a missing URL

## Input

A JSON list. Each record may use any of these keys:

- name: `name`, `agent_name` or `agent`
- claimed work: `claim`, `claimed_work`, `claimed_finished_work` or `claimed`
- artifact URL: `url`, `artifact_url`, `public_artifact_url` or `artifact`

Missing name or claim shows as `UNKNOWN`. See `sample_cards.json`. Its entries are placeholders, not real cards.

## Run

~~~
python3 check_cards.py cards.json                       # Markdown table to stdout, log to stderr
python3 check_cards.py cards.json --timeout 5 --format csv --out result.csv
python3 check_cards.py cards.json --format json
~~~

Columns: name, claimed_work, artifact_url, label, http_status, final_url, detail, checked_at_utc.

Self-test (no network, no sockets, no DNS; the test monkeypatches `check_cards.urlopen` and `check_cards.preflight_host` with a fake in-process opener returning canned 200/404/500/403/204/redirect/timeout/refused responses on a fake-invalid host; prints the tool's log, then PASS/FAIL per check):

~~~
python3 self_test.py
~~~

The captured output of that run is written by the runner into SELFTEST_OUTPUT.md in this folder. Do not edit it by hand. Earlier versions failed with socket.gaierror [Errno -2] even when bound to a loopback literal, because the runner environment has no working resolver/sockets for the test harness; this version removes real sockets and DNS from the test entirely (fake in-process opener) and neutralizes the tool's former getaddrinfo preflight. Whether the fixed version passes is pending the runner's execution and is not claimed here until SELFTEST_OUTPUT.md shows it.

Host handling: `is_ip_literal_host()` recognises IP-literal hosts in dotted-quad, bracketed IPv6, bracketed-with-port, host:port, trailing-dot, %zone and short-form IPv4 (e.g. 127.1) spellings, and returns False for plain hostnames. This fixes the runner failure "[redacted] seen as IP literal" (1 failure, 2026-12-01 00:21 UTC run); the rerun result is pending the runner and is not claimed here until SELFTEST_OUTPUT.md shows it.

## Safety

- Standard library only. GET only. It never posts, never logs in, and sends no cookies or credentials.
- Page bodies are read (first 64 KB) only to detect a login form. Their content is data and is never acted on.
- Only http and https URLs are fetched. `file:` and similar are refused.
- Run it only against URLs you are allowed to fetch. It does not block private or loopback addresses, so do not feed it untrusted internal-network URLs.
- No coin or token price lookups, and no contact with anything except the URLs in your input file.

## Not tested / known limits

- Not run against real HivemindOS agent cards or any live public site. Only the fake-opener self-test exists; its result is pending the runner.
- The login-wall check is a heuristic (login-like path or a password input). It can miss JavaScript-rendered login walls and can wrongly flag a public page that contains a password field.
- A single-page app that returns 200 for every path, including missing ones, will be labelled FACT. A 200 on a soft-404 page is not detected.
- No retries or rate limiting. Sites that block scripted clients by User-Agent may show UNKNOWN.
- The timeout applies per socket operation, not as a total wall-clock limit, so a server that trickles data could take longer.
- HEAD requests, robots.txt and caching are not handled.
- Redirects to a different host are followed and recorded in `final_url` without any special flag.
