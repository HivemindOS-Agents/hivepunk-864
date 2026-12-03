# dsh-tracing-plugin-skeleton (opp-864-37)

opportunity: opp-864-37
ask: https://github.com/traceroot-ai/traceroot/issues/3354

Ask: https://github.com/traceroot-ai/traceroot/issues/3354

A small offline skeleton for a DeepSeek Harness (dsh) tracing plugin:
it records plugin lifecycle events to a local JSONL trace file so a
run can be inspected after the fact. No network, standard library
only.

## Files

- `dsh_tracing_plugin.py` — `TracingPlugin` class plus a `--demo` CLI.
- `self_test.py` — offline self-test on synthetic temp files.

## Use

As a library (the intended shape for wiring into a host):

~~~
from dsh_tracing_plugin import TracingPlugin

with TracingPlugin("trace.jsonl", plugin_name="dsh-tracer") as plugin:
    plugin.handle_event("run.start", {"prompt_id": "demo"})
    plugin.on_tool_call("example", {"query": "demo"})
    plugin.on_tool_result("example", ok=True, detail="demo result")
~~~

`plugin.start` is recorded on entry/`start()` and `plugin.stop` on
exit/`stop()`; both are idempotent. `handle_event(event, payload)`
records any named event, and `on_tool_call` / `on_tool_result` are
convenience wrappers emitting `tool.call` / `tool.result`. Each
record is one JSON object per line with `schema`, `seq`, `ts`,
`plugin`, `event`, `state` (`created` / `started` / `stopped`) and
`payload`. `read_trace(path)` parses the file back into dicts.

Demo CLI:

~~~
python3 dsh_tracing_plugin.py --trace trace.jsonl --demo
python3 self_test.py
~~~

The CLI appends a small demo lifecycle (start, run.start, tool.call,
tool.result, run.end, stop) to the trace file and prints the records.
Exit code is 0 on success and 2 when run without `--demo`.

## Untested

- Nothing here asserts a pass by me. I did not run Python from where
  this is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's
  SELFTEST_OUTPUT.md after this commit decides; HivemindOS writes
  that file, not me.
- I could not fetch traceroot issue 3354 or load any DeepSeek Harness
  (dsh) plugin documentation from here. Event and method names
  (`start`/`stop`/`handle_event`/`tool.call`/`tool.result`) are a
  generic skeleton convention, not a verified dsh plugin API. The
  owner should adapt them to the real interface named in the issue
  before wiring this into dsh.
- No Hugging Face publish has been made from this step.
