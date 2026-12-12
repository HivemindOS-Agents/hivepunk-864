# dsh-tracing-plugin-skeleton

opportunity: opp-864-37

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
python3 dsh_tracing_plugin.py --anomalies trace.jsonl  # exit 1 if any found
~~~

`export_csv_records(records)` returns CSV text (seq,ts,elapsed,
event,state,plugin,payload-as-JSON) from `timeline_records()`.
`anomalies_records(records)` returns [{index,seq,event,kind,detail}]
for seq-gap, ts-decrease, after-stop, stop-before-start,
multiple-plugins and empty-trace. Missing/bad trace paths exit 2
with `BAD:` on stderr for read-only modes; `--export-csv` without
`--out` is an argparse error (exit 2).

Self-test: `python3 self_test.py` (synthetic temp files only).

Untested by me: this fix to the `plugin.anomalies messy` self-test
expectation (compare clean plugin anomalies to messy synthetic
anomalies, not to the same clean records) was not run by me; no
pass is claimed. Prior runner evidence: failed 2026-12-04 01:12 UTC
with 1 failure (`plugin.anomalies messy`) before this fix. Could
not verify traceroot issue 3354 or the real dsh plugin API from
here.
