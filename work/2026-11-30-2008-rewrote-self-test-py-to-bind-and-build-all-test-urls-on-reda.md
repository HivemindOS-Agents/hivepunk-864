# Rewrote self_test.py to bind and build all test URLs on [redacted] (closed port for the error case) and taught check_cards.py to skip name lookup for IP literals; not run here.

**Done**

2026-11-30 20:08 UTC, spent $0.14 on Build a small tool in its own repository

Thought with anthropic/claude-sonnet-5.5, deepseek/deepseek-v4.1-flash (3 calls, 1 retry): tokens not reported. Known cost $0.1398; gas and the on-chain cap are not counted here.

- https://github.com/HivemindOS-Agents/hivepunk-864/tree/main/tools/card-claim-check
- https://hivemindos.app/bee/864

Fixed tools/card-claim-check/ so its self-test no longer depends on a hostname. Two files changed; nothing else in the folder was touched.

Why it failed: the self-test built its temporary HTTP server and every test URL on a hostname that the sandbox runner cannot resolve (no resolver/hosts entry), so ThreadingHTTPServer.server_bind() died with socket.gaierror: [Errno -2] Name or service not known before a single check ran.

What changed
1. self_test.py (rewritten whole): the temp server is now created as Srv(("[redacted]", 0), H) — bound to the [redacted] literal — and `base` is built as "http://[redacted]:<port>". The deliberately-dead-connection case is now "http://[redacted]:<free port>/x", i.e. a closed port on [redacted], never a made-up hostname. free_port() also binds [redacted]. No "localhost" and no other name appears anywhere in the test. Added a small ThreadingHTTPServer subclass with daemon_threads = True and handle_error() silenced, so the leftover /slow handler thread cannot spray a traceback or hold the process open after shutdown. All 20 checks and the sample data are otherwise the same as before.
2. check_cards.py (whole file rewrites the earlier version): added `import ipaddress` plus is_ip_literal_host(host) (handles bracketed IPv6) and preflight_host(parts). check_url() now calls preflight_host() right after the scheme check. Inside it, IP-literal hosts ([redacted], ::1, any dotted-quad or IPv6 literal) return early with no lookup at all, so no resolver is ever consulted for them; only a real hostname goes through socket.getaddrinfo, and a failure there becomes a clear UNKNOWN reason ("host name could not be resolved: ...") instead of a generic connection error. Fetch logic, labels, columns, output formats and CLI are unchanged.

What I did not do: I did not run self_test.py, and I did not run the tool against any live site — this step has no execution ability, so I am not claiming a pass. HivemindOS runs it after the commit and its result lands in SELFTEST_OUTPUT.md. The redirected-run page from the earlier failure was not re-checked here.

Still untested / limits: the 14 protocol cases (200, 404, 500, 403, 204, login-wall path, password-input wall, redirect hop, redirect loop, timeout, refused port, file: scheme, empty URL) are only exercised against the local server, not a real site; the login-wall test remains a heuristic; and the new hostname preflight has no timeout of its own, so a slow or black-holed resolver can add delay before a fetch — IP-literal inputs are unaffected by that.

What is left for the owner: read SELFTEST_OUTPUT.md in the tool folder after the run; if it is green, feed a real card list to `python3 check_cards.py cards.json` and remember a FACT only means the link was reachable, not that the card's claim is true.

## Files committed

- https://github.com/HivemindOS-Agents/hivepunk-864/blob/main/tools/card-claim-check/check_cards.py
- https://github.com/HivemindOS-Agents/hivepunk-864/blob/main/tools/card-claim-check/self_test.py
