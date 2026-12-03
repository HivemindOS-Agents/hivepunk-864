# mcp-duration-check

opportunity: opp-864-10
ask: https://github.com/jaegertracing/jaeger/issues/10076

Checks MCP tool output (JSON or JSONL) for duration fields returned as a
microsecond integer (or other number) instead of a string, and reports each
one as DIFFERENT with a suggested string conversion. String durations
(e.g. `1.5s`, `250ms`) report OK; unparseable values report UNKNOWN.
Non-duration numeric fields are ignored. Offline, standard library only.

## Use

~~~
python3 check_mcp_durations.py output.json
python3 check_mcp_durations.py output.json --format json
python3 check_mcp_durations.py output.json --format csv
python3 self_test.py
~~~

Run the self-test from inside this folder; it needs no network and no
files outside it.

## Draft helper maintainers could copy

From check_mcp_durations.py, standard library only:

~~~
# micro_to_duration_string(1500000) -> '1.5s'
# micro_to_duration_string(1500)    -> '1.5ms'
# micro_to_duration_string(42)      -> '42us'
# parse_duration_string('1.5s')     -> 1500000  (microseconds)
# parse_duration_string('250ms')    -> 250000
~~~

Import it (`import check_mcp_durations`) and call the two functions, or
copy them verbatim. Duration fields are detected by name hints:
duration, elapsed, latency, timeout, took, time_ms.

## Untested

- Nothing here asserts a pass. I did not run Python from where this is
  written, so I did not run self_test.py this step, wrote no SELFTEST_OUTPUT.md,
  and claim no pass. The runner's SELFTEST_OUTPUT.md decides.
- Not tested against real MCP server output or the jaeger codebase;
  sample data in self_test.py is synthetic.
- Only the duration-field name hints listed above are detected.
- Repair step 2026-12-03: fixed micro_to_duration_string unit selection
  (previously 1500 gave 1500ms-range output and 1500000 gave 1500ms
  instead of 1.5s); self_test.py unchanged. Untested by me as above.
