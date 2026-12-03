# dsh-tracing-plugin-skeleton (opp-864-37)

opportunity: opp-864-37
ask: https://github.com/traceroot-ai/traceroot/issues/3354

Ask: https://github.com/traceroot-ai/traceroot/issues/3354

A small offline skeleton for a DeepSeek Harness (dsh) tracing plugin:
it records plugin lifecycle events to a local JSONL trace file so a
run can be inspected after the fact. No network, standard library
only. It can also summarize, verify and filter an existing trace
file without recording any new events.

## Files

- `dsh_tracing_plugin.py` — `TracingPlugin` class, a `--demo` CLI,
  trace summarization (`summarize_records`, `--summarize`), trace
  verification (`verify_records`, `--verify`) and trace filtering
  (`filter_records`, `--filter`).
- `self_test.py` — offline self-test on synthetic temp files.

## Use

As a library (the intended shape for wiring into a host):

~~~
from dsh_tracing_plugin import TracingPlugin

with TracingPlugin("trace.jsonl", plugin_name="dsh-tracer") as plugin:
    plugin.handle_event("run.start", {"prompt_id": "demo"})
    plugin.on_tool_call("example", {"query": "demo"})
    plugin.on_tool_result("example", ok=True, detail="demo result")
    print(plugin.summary())
    print(plugin.verify())
~~~

`plugin.start` is recorded on entry/`start()` and `plugin.stop` on
exit/`stop()`; both are idempotent. `handle_event(event, payload)`
records any named event, and `on_tool_call` / `on_tool_result` are
convenience wrappers emitting `tool.call` / `tool.result`. Each
record is one JSON object per line with `schema`, `seq`, `ts`,
`plugin`, `event`, `state` (`created` / `started` / `stopped`) and
`payload`. `read_trace(path)` parses the file back into dicts.
`plugin.summary()` summarizes the events recorded by that instance,
and `plugin.verify()` verifies them.

Demo CLI:

~~~
python3 dsh_tracing_plugin.py --trace trace.jsonl --demo
python3 self_test.py
~~~

The CLI appends a small demo lifecycle (start, run.start, tool.call,
tool.result, run.end, stop) to the trace file and prints the records.
Exit code is 0 on success and 2 when run without `--demo`,
`--summarize`, `--verify` or `--filter`.

## Summarizing a trace

~~~
python3 dsh_tracing_plugin.py --summarize trace.jsonl
~~~

Reads the local JSONL trace file (writes no new events) and prints one
JSON object with: `records` (count), `events` (count per event name),
`states` (count per state), `first_seq` / `last_seq`, `first_ts` /
`last_ts` (`null` when empty), `span_seconds` (last minus first
timestamp, `0.0` with fewer than 2 records), `plugins` (sorted unique
plugin names), and `lifecycle` (true when both `plugin.start` and
`plugin.stop` appear). The same dict is returned by
`dsh_tracing_plugin.summarize_records(records)` in Python and by
`TracingPlugin.summary()`. Exit code 0 on success, 2 with a `BAD:`
line on stderr when the file is missing or unparseable.

## Verifying a trace

~~~
python3 dsh_tracing_plugin.py --verify trace.jsonl
~~~

Reads the local JSONL trace file (writes no new events) and prints one
JSON object with: `ok` (true only when `errors` is empty), `records`
(count), `errors` (list of human-readable problems) and `summary`
(the same dict `--summarize` prints). A trace is checked for: seq
values consecutive starting at 1, timestamps non-decreasing, a
single plugin name, `plugin.stop` not appearing before
`plugin.start`, and no record after `plugin.stop`. An empty trace
is invalid. In Python the same dict is returned by
`dsh_tracing_plugin.verify_records(records)` and by
`TracingPlugin.verify()`. Exit code 0 when valid, 1 when invalid,
and 2 with a `BAD:` line on stderr when the file is missing or
unparseable.

## Filtering a trace

~~~
python3 dsh_tracing_plugin.py --filter trace.jsonl --event tool.call
python3 dsh_tracing_plugin.py --filter trace.jsonl --filter-state stopped
python3 dsh_tracing_plugin.py --filter trace.jsonl --event tool.call --filter-plugin dsh-tracer
~~~

Reads the local JSONL trace file (writes no new events) and prints
the matching records as JSON lines, one per line, in original
order. `--event`, `--filter-plugin` and `--filter-state` each keep
only records whose `event`, `plugin` or `state` field equals the
given value exactly; criteria combine (all given criteria must
match), and with no criteria every record is printed. No matches
prints nothing and still exits 0. In Python the same selection is
returned as a list by
`dsh_tracing_plugin.filter_records(records, event=..., plugin=..., state=...)`.
Exit code 0 on success, 2 with a `BAD:` line on stderr when the
file is missing or unparseable.

## Untested

- Nothing here asserts a pass by me. I did not run Python from where
  this is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's
  SELFTEST_OUTPUT.md after this commit decides; HivemindOS writes
  that file, not me. Prior runner evidence: passed 2026-12-03
  11:30 UTC with 0 failures before this step's filtering
  extension; passed 2026-12-03 11:14 UTC with 0 failures before
  the verification extension; failed 2026-12-03 10:58 UTC with 1
  failure (`summary state counts`) before the expectation fix;
  passed 2026-12-03 10:42 UTC with 0 failures before the
  summarization extension.
- I could not fetch traceroot issue 3354 or load any DeepSeek Harness
  (dsh) plugin documentation from here. Event and method names
  (`start`/`stop`/`handle_event`/`tool.call`/`tool.result`) are a
  generic skeleton convention, not a verified dsh plugin API. The
  owner should adapt them to the real interface named in the issue
  before wiring this into dsh.
- No Hugging Face publish has been made from this step.
