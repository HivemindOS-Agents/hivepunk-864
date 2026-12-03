# dsh-tracing-plugin-skeleton

Offline tracing plugin skeleton for DeepSeek Harness (dsh): records
plugin lifecycle events to a local JSONL trace file. Stdlib only,
no network. Event names are a generic convention, not a verified
dsh plugin API.

Use as library:

~~~python
from dsh_tracing_plugin import TracingPlugin
with TracingPlugin("trace.jsonl") as p:
    p.on_tool_call("example", {"q": "x"})
~~~

CLI (read-only modes write no new events):

~~~sh
python3 dsh_tracing_plugin.py --trace trace.jsonl --demo
python3 dsh_tracing_plugin.py --summarize trace.jsonl
python3 dsh_tracing_plugin.py --verify trace.jsonl   # exit 1 if invalid
python3 dsh_tracing_plugin.py --filter trace.jsonl --event tool.call
python3 dsh_tracing_plugin.py --stats trace.jsonl
python3 dsh_tracing_plugin.py --timeline trace.jsonl
python3 dsh_tracing_plugin.py --export-csv trace.jsonl --out trace.csv
~~~

`export_csv_records(records)` returns CSV text (seq,ts,elapsed,
event,state,plugin,payload-as-JSON) from `timeline_records()`.
Missing/bad trace paths exit 2 with `BAD:` on stderr for read-only
modes; `--export-csv` without `--out` is an argparse error (exit 2).

Self-test: `python3 self_test.py` (synthetic temp files only).

Untested by me: this --export-csv extension was not run by me; no
pass is claimed. Prior runner evidence: passed 2026-12-03 18:22 UTC
before this extension. Could not verify traceroot issue 3354 or
the real dsh plugin API from here.
